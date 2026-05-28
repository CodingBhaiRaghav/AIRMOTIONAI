import time
import logging
import os
import urllib.request
from dataclasses import dataclass
from typing import List, Optional, Any

import cv2
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

logger = logging.getLogger("airmotion.hand_tracker")

@dataclass
class HandData:
    """Data object containing tracking results."""
    landmarks: List[Any]  # List of mediapipe normalized landmarks
    handedness: str       # "Left" or "Right"
    confidence: float
    is_detected: bool

class HandTracker:
    """
    Wrapper around MediaPipe Hands Tasks API.
    """
    
    def __init__(self, 
                 model_complexity: int = 0, 
                 max_hands: int = 1, 
                 min_detection_confidence: float = 0.7, 
                 min_tracking_confidence: float = 0.6):
        
        logger.info(f"Initializing HandTracker Tasks API")
        
        # Download model if not exists
        model_dir = os.path.join(os.path.dirname(__file__), "..", "assets")
        os.makedirs(model_dir, exist_ok=True)
        model_path = os.path.join(model_dir, "hand_landmarker.task")
        
        if not os.path.exists(model_path):
            logger.info("Downloading mediapipe hand_landmarker.task model...")
            url = 'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task'
            urllib.request.urlretrieve(url, model_path)
            logger.info("Model downloaded successfully.")
            
        base_options = python.BaseOptions(model_asset_path=model_path)
        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            num_hands=max_hands,
            min_hand_detection_confidence=min_detection_confidence,
            min_hand_presence_confidence=min_tracking_confidence,
            running_mode=vision.RunningMode.VIDEO
        )
        
        self.landmarker = vision.HandLandmarker.create_from_options(options)
        
    def process(self, frame_bgr: np.ndarray, timestamp_ms: Optional[int] = None) -> HandData:
        if frame_bgr is None:
            return HandData([], "", 0.0, False)
            
        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame_rgb)
        
        if timestamp_ms is None:
            timestamp_ms = int(time.perf_counter() * 1000)
            
        result = self.landmarker.detect_for_video(mp_image, timestamp_ms)
        
        if not result.hand_landmarks:
            return HandData([], "", 0.0, False)
            
        landmarks = result.hand_landmarks[0]
        
        handedness_label = "Unknown"
        confidence = 0.0
        if result.handedness:
            handedness_info = result.handedness[0][0]
            handedness_label = handedness_info.category_name
            confidence = handedness_info.score
            
        return HandData(
            landmarks=landmarks,
            handedness=handedness_label,
            confidence=confidence,
            is_detected=True
        )
        
    def close(self):
        if hasattr(self, 'landmarker') and self.landmarker:
            self.landmarker.close()
            logger.info("HandTracker closed")
