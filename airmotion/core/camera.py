"""
AirMotion AI — Threaded Camera Capture.

Captures webcam frames in a dedicated daemon thread to ensure
the main pipeline never blocks waiting for I/O.
"""

import threading
import time
import logging
import sys
from queue import Queue, Empty
from typing import Optional, Tuple, List

import cv2
import numpy as np

from airmotion.config import Config

logger = logging.getLogger("airmotion.camera")

class CameraCapture:
    """
    High-performance webcam capture running in a separate thread.
    Uses a bounded queue (maxsize=2) with frame dropping to prevent lag.
    """
    
    def __init__(self, camera_id: int = 0, width: int = 640, height: int = 480, flip: bool = True):
        self.camera_id = camera_id
        self.width = width
        self.height = height
        self.flip = flip
        
        self.cap: Optional[cv2.VideoCapture] = None
        # Queue size 2: one being read, one waiting. If full, drop oldest.
        self.frame_queue: Queue[np.ndarray] = Queue(maxsize=2)
        
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self.is_running = False
        
        self.actual_width = 0
        self.actual_height = 0
        self.actual_fps = 0.0
        
    def start(self) -> bool:
        """Start the camera capture thread."""
        if self.is_running:
            return True
            
        logger.info(f"Starting camera {self.camera_id} at {self.width}x{self.height}")
        
        # Try DirectShow backend on Windows for better performance and controls
        if sys.platform == 'win32':
            self.cap = cv2.VideoCapture(self.camera_id, cv2.CAP_DSHOW)
        else:
            self.cap = cv2.VideoCapture(self.camera_id)
            
        if not self.cap or not self.cap.isOpened():
            logger.error(f"Failed to open camera {self.camera_id}")
            return False
        
        # Prefer MJPG codec for faster frame decode at higher resolutions
        try:
            fourcc = cv2.VideoWriter_fourcc(*'MJPG')
            self.cap.set(cv2.CAP_PROP_FOURCC, fourcc)
        except Exception:
            pass
            
        # Request resolution
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        
        # Explicit FPS cap for consistent frame pacing
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        
        # Reduce internal buffer to 1 frame to minimize latency
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
        # Disable autofocus if possible to prevent hunting
        self.cap.set(cv2.CAP_PROP_AUTOFOCUS, 0)
        
        # Read back actual resolution (camera may not support exact request)
        self.actual_width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.actual_height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.actual_fps = self.cap.get(cv2.CAP_PROP_FPS)
        
        # Sanity check: if the camera returned 0 dimensions, try reading a frame
        if self.actual_width == 0 or self.actual_height == 0:
            ret, test_frame = self.cap.read()
            if ret and test_frame is not None:
                self.actual_height, self.actual_width = test_frame.shape[:2]
                logger.info(f"Detected resolution from test frame: {self.actual_width}x{self.actual_height}")
        
        logger.info(f"Camera opened successfully. Actual: {self.actual_width}x{self.actual_height} @ {self.actual_fps}fps")
        
        self._stop_event.clear()
        self.is_running = True
        
        self._thread = threading.Thread(target=self._capture_loop, daemon=True, name="CameraCapture")
        self._thread.start()
        
        return True
        
    def _capture_loop(self):
        """Internal capture loop running on the dedicated thread."""
        consecutive_failures = 0
        
        while not self._stop_event.is_set():
            if self.cap is None or not self.cap.isOpened():
                time.sleep(0.1)
                continue
                
            ret, frame = self.cap.read()
            
            if not ret or frame is None:
                consecutive_failures += 1
                logger.warning(f"Failed to read frame (failure {consecutive_failures})")
                
                if consecutive_failures > 30: # ~1 second of failures
                    logger.error("Camera disconnected or failing, attempting reconnect...")
                    self._reconnect()
                    consecutive_failures = 0
                time.sleep(0.03) # Wait before retry
                continue
                
            consecutive_failures = 0
            
            if self.flip:
                frame = cv2.flip(frame, 1) # Mirror horizontally
                
            # Put in queue, drop oldest if full to maintain zero latency
            try:
                if self.frame_queue.full():
                    try:
                        self.frame_queue.get_nowait()
                    except Empty:
                        pass
                self.frame_queue.put(frame, timeout=0.1)
            except Exception as e:
                pass # Queue full or other error, just drop frame
                
    def _reconnect(self):
        """Attempt to reconnect to the camera."""
        if self.cap:
            self.cap.release()
            
        time.sleep(1.0) # Wait for device to settle
        
        if sys.platform == 'win32':
            self.cap = cv2.VideoCapture(self.camera_id, cv2.CAP_DSHOW)
        else:
            self.cap = cv2.VideoCapture(self.camera_id)
            
        if self.cap and self.cap.isOpened():
            try:
                fourcc = cv2.VideoWriter_fourcc(*'MJPG')
                self.cap.set(cv2.CAP_PROP_FOURCC, fourcc)
            except Exception:
                pass
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
            self.cap.set(cv2.CAP_PROP_FPS, 30)
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            self.cap.set(cv2.CAP_PROP_AUTOFOCUS, 0)
            logger.info("Camera reconnected successfully")
        else:
            logger.error("Camera reconnection failed")
            
    def read(self) -> Optional[np.ndarray]:
        """Get the latest frame. Returns None if no frame is ready."""
        try:
            return self.frame_queue.get_nowait()
        except Empty:
            return None
            
    def stop(self):
        """Stop capture and release resources."""
        logger.info("Stopping camera capture...")
        self.is_running = False
        self._stop_event.set()
        
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
            
        if self.cap:
            self.cap.release()
            self.cap = None
            
        # Empty queue
        while not self.frame_queue.empty():
            try:
                self.frame_queue.get_nowait()
            except Empty:
                break
                
        logger.info("Camera stopped")
        
    @staticmethod
    def list_cameras() -> List[Tuple[int, str]]:
        """Attempt to list available cameras."""
        # Simple probing approach
        available = []
        for i in range(5):
            cap = cv2.VideoCapture(i, cv2.CAP_DSHOW if sys.platform == 'win32' else 0)
            if cap.isOpened():
                available.append((i, f"Camera {i}"))
                cap.release()
        return available
