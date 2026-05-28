"""
AirMotion AI — Application Orchestrator.

Coordinates all subsystems: camera capture, hand tracking,
gesture recognition, mouse control, and UI.

This is the central hub that wires everything together
and manages the application lifecycle.
"""

import sys
import time
import threading
import logging
from typing import Optional

import numpy as np

from airmotion.config import Config
from airmotion.constants import (
    APP_NAME, APP_VERSION, GestureType, ActionType,
    PerformanceProfile,
)

logger = logging.getLogger("airmotion.app")


class ProcessingThread(threading.Thread):
    """
    Main processing pipeline running on a dedicated thread.
    
    Pipeline: Camera Frame -> Hand Tracking -> Gesture Recognition -> Action Dispatch
    
    This thread handles all the real-time processing, keeping the UI thread
    responsive. Communication with UI is via Qt signals (thread-safe).
    """
    
    def __init__(self, app: "AirMotionApp"):
        super().__init__(daemon=True, name="AirMotion-Processing")
        self.app = app
        self._stop_event = threading.Event()
        self._pause_event = threading.Event()
        self._pause_event.set()  # Start unpaused
        self.frame_count = 0
        self.processing = False
    
    def run(self):
        """Main processing loop."""
        from airmotion.core.camera import CameraCapture
        from airmotion.core.hand_tracker import HandTracker
        from airmotion.core.smoothing import SmoothingPipeline
        from airmotion.core.mouse_controller import MouseController
        from airmotion.core.gesture_recognizer import GestureRecognizer
        from airmotion.core.action_dispatcher import ActionDispatcher
        from airmotion.core.performance_monitor import PerformanceMonitor
        import cv2
        from airmotion.constants import HAND_CONNECTIONS
        
        config = Config.instance()
        perf = PerformanceMonitor()
        self.app.performance_monitor = perf
        
        camera = None
        tracker = None
        try:
            # Initialize subsystems
            logger.info("Initializing camera...")
            camera = CameraCapture(
                camera_id=config.get("camera_id"),
                width=config.get("camera_width"),
                height=config.get("camera_height"),
                flip=config.get("camera_flip"),
            )
            self.app.camera = camera
            
            logger.info("Initializing hand tracker...")
            tracker = HandTracker(
                model_complexity=config.get("model_complexity"),
                max_hands=config.get("max_hands"),
                min_detection_confidence=config.get("min_detection_confidence"),
                min_tracking_confidence=config.get("min_tracking_confidence"),
            )
            self.app.tracker = tracker
            
            logger.info("Initializing smoothing pipeline...")
            smoother = SmoothingPipeline.from_config(config)
            
            logger.info("Initializing mouse controller...")
            mouse = MouseController()
            self.app.mouse_controller = mouse
            
            logger.info("Initializing gesture recognizer...")
            recognizer = GestureRecognizer()
            self.app.gesture_recognizer = recognizer
            
            logger.info("Initializing action dispatcher...")
            dispatcher = ActionDispatcher(mouse)
            self.app.action_dispatcher = dispatcher
        except Exception:
            logger.exception("Failed to initialize processing pipeline")
            if self.app.ui_signals:
                self.app.ui_signals.status_changed.emit("error")
            return
        
        # Determine frame skip from performance profile
        profile_name = config.get("performance_profile", "medium")
        profile = PerformanceProfile.ALL_PROFILES.get(profile_name, PerformanceProfile.MEDIUM)
        process_every_n = profile.get("process_every_n_frames", 1)
        
        logger.info("Starting camera capture...")
        if not camera.start():
            logger.error("Camera startup failed")
            if self.app.ui_signals:
                self.app.ui_signals.status_changed.emit("camera_error")
            tracker.close()
            return

        # Signal UI that engine is ready only after camera startup succeeds
        if self.app.ui_signals:
            self.app.ui_signals.engine_ready.emit()
        
        logger.info("Processing thread started")
        self.processing = True
        
        skip_counter = 0
        last_landmarks = None
        last_hand_data = None
        frame_emit_counter = 0  # Throttle UI frame emission
        consecutive_errors = 0  # Track errors for circuit-breaker
        
        def _draw_skeleton(frame, landmarks):
            """Draw hand skeleton on frame. Extracted to avoid duplication."""
            try:
                h, w = frame.shape[:2]
                for connection in HAND_CONNECTIONS:
                    s_idx, e_idx = connection
                    if s_idx < len(landmarks) and e_idx < len(landmarks):
                        pt1 = (int(landmarks[s_idx].x * w), int(landmarks[s_idx].y * h))
                        pt2 = (int(landmarks[e_idx].x * w), int(landmarks[e_idx].y * h))
                        cv2.line(frame, pt1, pt2, (255, 0, 0), 2)
                for i, lm in enumerate(landmarks):
                    pt = (int(lm.x * w), int(lm.y * h))
                    color = (0, 255, 255) if i in (4, 8, 12, 16, 20) else (255, 0, 0)
                    radius = 4 if i in (4, 8, 12, 16, 20) else 3
                    cv2.circle(frame, pt, radius, color, -1)
            except Exception:
                pass  # Never crash on drawing
        
        def _safe_emit_frame(frame):
            """Emit a deep copy of the frame to the UI thread safely."""
            nonlocal frame_emit_counter
            if not self.app.ui_signals:
                return
            frame_emit_counter += 1
            # Throttle: skip every other UI frame when FPS > 30
            # to reduce Qt event queue pressure
            if perf.fps > 30 and frame_emit_counter % 2 != 0:
                return
            try:
                # CRITICAL: deep copy the frame data so QImage doesn't
                # reference memory that the camera thread may overwrite
                frame_copy = frame.copy()
                self.app.ui_signals.frame_ready.emit(frame_copy)
            except Exception:
                pass  # Never crash on frame emission
        
        while not self._stop_event.is_set():
            # Handle pause
            self._pause_event.wait(timeout=0.1)
            if self._stop_event.is_set():
                break
            if not self._pause_event.is_set():
                continue
            
            try:
                perf.frame_start()
                
                # 1. Capture frame
                perf.stage_start("capture")
                frame = camera.read()
                perf.stage_end("capture")
                
                if frame is None:
                    time.sleep(0.01)
                    continue
                
                self.frame_count += 1
                skip_counter += 1
                consecutive_errors = 0  # Reset error counter on successful read
                
                # Frame skipping for low-end systems
                if skip_counter < process_every_n:
                    # In 60Hz decoupled mode, skipped frames do not need to update cursor,
                    # saving significant CPU cycles.
                    
                    # Draw landmarks and emit on skipped frames too
                    if last_landmarks is not None and config.get("show_skeleton_overlay", True):
                        _draw_skeleton(frame, last_landmarks)
                    
                    _safe_emit_frame(frame)
                    perf.frame_end()
                    continue
                skip_counter = 0
                
                # 2. Hand tracking
                perf.stage_start("inference")
                timestamp_ms = int(time.perf_counter() * 1000)
                hand_data = tracker.process(frame, timestamp_ms)
                perf.stage_end("inference")
                
                # 3. Process landmarks
                if hand_data and hand_data.is_detected:
                    landmarks = hand_data.landmarks
                    last_landmarks = landmarks
                    last_hand_data = hand_data

                    # Send landmarks to UI (always, regardless of tracking state)
                    if self.app.ui_signals:
                        self.app.ui_signals.landmarks_ready.emit(landmarks)
                        self.app.ui_signals.status_changed.emit("active")

                    # Always recognize gestures so the UI can display them
                    perf.stage_start("gesture")
                    gesture_event = recognizer.recognize(landmarks)
                    perf.stage_end("gesture")

                    # Always update UI with gesture info
                    if self.app.ui_signals and gesture_event:
                        self.app.ui_signals.gesture_detected.emit(
                            gesture_event.gesture_type,
                            gesture_event.confidence,
                        )

                    # ── Always dispatch system gestures (e.g. TOGGLE_TRACKING) ──
                    # regardless of tracking_enabled, so that Grab can re-enable
                    # tracking after it was disabled.
                    _system_dispatched = False
                    if gesture_event and gesture_event.is_triggered:
                        gesture_action = config.get("gesture_actions", {}).get(
                            gesture_event.gesture_type
                        )
                        if gesture_action == ActionType.TOGGLE_TRACKING:
                            perf.stage_start("dispatch")
                            dispatcher.dispatch(gesture_event, 0, 0)
                            perf.stage_end("dispatch")
                            _system_dispatched = True

                    if config.get("tracking_enabled") and gesture_event:
                        # 3a. Smooth cursor position (index finger tip)
                        perf.stage_start("smoothing")
                        raw_x = landmarks[8].x  # INDEX_TIP
                        raw_y = landmarks[8].y
                        smooth_x, smooth_y = smoother.filter(raw_x, raw_y)
                        perf.stage_end("smoothing")

                        # 3b. Map to screen and apply post-filters
                        if smooth_x is not None:
                            from airmotion.utils.screen_utils import map_to_screen
                            screen_x, screen_y = map_to_screen(
                                smooth_x, smooth_y,
                                config.get("sensitivity"),
                                config.get("edge_zone"),
                            )

                            # Apply dead-zone and interpolation in pixel space
                            screen_x, screen_y = smoother.apply_screen_post_filters(
                                screen_x, screen_y
                            )
                            screen_x = int(screen_x)
                            screen_y = int(screen_y)

                            # Move cursor unless it's a non-movement action-triggering gesture
                            non_moving_gestures = (
                                GestureType.GRAB,
                                GestureType.THUMBS_UP,
                                GestureType.THUMBS_DOWN,
                                GestureType.VICTORY,
                                GestureType.SWIPE_LEFT,
                                GestureType.SWIPE_RIGHT,
                                GestureType.OPEN_PALM,
                                GestureType.THREE_FINGERS,
                            )
                            if gesture_event.gesture_type not in non_moving_gestures:
                                mouse.move_to(screen_x, screen_y)

                            # Dispatch gesture actions (skip system gestures already handled)
                            if gesture_event.is_triggered and not _system_dispatched:
                                perf.stage_start("dispatch")
                                dispatcher.dispatch(gesture_event, screen_x, screen_y)
                                perf.stage_end("dispatch")

                                # Log to gesture history
                                if hasattr(self.app, 'gesture_history') and self.app.gesture_history:
                                    self.app.gesture_history.record(
                                        gesture_event.gesture_type,
                                        gesture_event.confidence,
                                    )
                    elif not config.get("tracking_enabled"):
                        # Tracking disabled but hand visible — still smooth for preview
                        perf.stage_start("smoothing")
                        raw_x = landmarks[8].x
                        raw_y = landmarks[8].y
                        smoother.filter(raw_x, raw_y)
                        perf.stage_end("smoothing")
                else:
                    # No hand detected
                    last_landmarks = None
                    smoother.reset()
                    recognizer.reset()
                    mouse.reset()  # Clear interpolation target
                    
                    if self.app.ui_signals:
                        self.app.ui_signals.status_changed.emit("no_hand")
                        self.app.ui_signals.landmarks_ready.emit([])
                        self.app.ui_signals.gesture_detected.emit(GestureType.NONE, 0.0)
                
                # Draw landmarks on processed frame
                if last_landmarks is not None and config.get("show_skeleton_overlay", True):
                    _draw_skeleton(frame, last_landmarks)
                
                # Send frame to UI for display (deep copy for thread safety)
                _safe_emit_frame(frame)
                
                # 4. Update performance stats
                perf.frame_end()
                
                if self.app.ui_signals:
                    fps = perf.get_fps()
                    self.app.ui_signals.fps_updated.emit(fps)
            
            except Exception as e:
                # CRITICAL: Never let a single frame error kill the thread
                consecutive_errors += 1
                logger.warning(f"Frame processing error ({consecutive_errors}): {e}")
                
                if consecutive_errors > 50:
                    logger.error("Too many consecutive errors, stopping processing")
                    break
                
                time.sleep(0.01)  # Brief pause before retry
        
        # Cleanup
        logger.info("Processing thread stopping...")
        if camera:
            camera.stop()
        if tracker:
            tracker.close()
        self.processing = False
        logger.info("Processing thread stopped")
    
    def pause(self):
        """Pause processing (tracking continues in background but actions disabled)."""
        self._pause_event.clear()
        logger.info("Processing paused")
    
    def resume(self):
        """Resume processing."""
        self._pause_event.set()
        logger.info("Processing resumed")
    
    def is_paused(self) -> bool:
        return not self._pause_event.is_set()
    
    def stop(self):
        """Stop the processing thread."""
        self._stop_event.set()
        self._pause_event.set()  # Unblock if paused
        self.join(timeout=5.0)


class AirMotionApp:
    """
    Main application class.
    
    Coordinates all subsystems and manages the app lifecycle.
    Supports both GUI and headless modes.
    """
    
    def __init__(self, debug: bool = False, headless: bool = False):
        self.debug = debug
        self.headless = headless
        self.config = Config.instance()
        
        # Subsystem references (populated by processing thread)
        self.camera = None
        self.tracker = None
        self.mouse_controller = None
        self.gesture_recognizer = None
        self.action_dispatcher = None
        self.performance_monitor = None
        self.gesture_history = None
        self.processing_thread: Optional[ProcessingThread] = None
        
        # UI references
        self.qt_app = None
        self.main_window = None
        self.splash = None
        self.system_tray = None
        self.ui_signals = None
        self.hotkey_manager = None
        self._ui_initialized = False
        self._cleanup_done = False
    
    def run(self) -> int:
        """
        Run the application.
        
        Returns:
            Exit code (0 = success).
        """
        if self.headless:
            return self._run_headless()
        else:
            return self._run_gui()
    
    def _run_gui(self) -> int:
        """Run with full PySide6 GUI."""
        from PySide6.QtWidgets import QApplication
        from PySide6.QtCore import Qt, QTimer
        from PySide6.QtGui import QFont
        
        # Create QApplication
        self.qt_app = QApplication.instance() or QApplication(sys.argv)
        self.qt_app.setApplicationName(APP_NAME)
        self.qt_app.setApplicationVersion(APP_VERSION)
        self.qt_app.setQuitOnLastWindowClosed(False)  # Keep running in tray
        
        # Set default font
        font = QFont("Segoe UI", 10)
        self.qt_app.setFont(font)
        
        # Apply theme
        from airmotion.ui.theme import get_stylesheet
        self.qt_app.setStyleSheet(get_stylesheet())
        
        # Create UI signals bridge (for thread-safe communication)
        from airmotion.ui.main_window import UISignals
        self.ui_signals = UISignals()
        
        # Show splash screen
        from airmotion.ui.splash_screen import SplashScreen
        self.splash = SplashScreen()
        self.splash.show()
        self.splash.set_status("Initializing...")
        self.qt_app.processEvents()
        
        # Initialize gesture history
        from airmotion.gestures.gesture_history import GestureHistory
        self.gesture_history = GestureHistory()
        
        # Start the processing thread
        self.splash.set_status("Starting camera...")
        self.splash.set_progress(30)
        self.qt_app.processEvents()
        
        self.processing_thread = ProcessingThread(self)
        
        self.ui_signals.engine_ready.connect(self._on_engine_ready)
        
        # Start processing
        self.processing_thread.start()
        
        # If engine doesn't start in 10 seconds, show window anyway
        QTimer.singleShot(10000, self._force_show_main_window)
        
        # Run event loop
        exit_code = self.qt_app.exec()
        
        # Cleanup
        self._cleanup()
        
        return exit_code
    
    def _show_main_window(self):
        """Close splash and show main window."""
        if self.splash:
            self.splash.close()
            self.splash = None
        
        if self.main_window:
            if not self.config.get("start_minimized"):
                self.main_window.show()
            else:
                # Start minimized to tray
                if self.system_tray:
                    self.system_tray.show_notification(
                        "AirMotion AI is running in the system tray."
                    )
    
    def _force_show_main_window(self):
        """Force show main window if splash is still visible."""
        if self.splash and self.splash.isVisible():
            logger.warning("Engine took too long to start, showing window anyway")
            self._initialize_ui()
            self._show_main_window()

    def _on_engine_ready(self):
        """Finalize UI setup after the processing engine is ready."""
        self._initialize_ui()
        if self.splash:
            self.splash.set_status("Ready!")
            self.splash.set_progress(100)
            self.qt_app.processEvents()
        from PySide6.QtCore import QTimer
        QTimer.singleShot(500, self._show_main_window)

    def _initialize_ui(self):
        """Create main window and integration points once."""
        if self._ui_initialized:
            return

        if self.splash:
            self.splash.set_status("Loading interface...")
            self.splash.set_progress(70)
            self.qt_app.processEvents()

        from airmotion.ui.main_window import MainWindow
        from airmotion.ui.system_tray import SystemTray

        self.main_window = MainWindow(self.ui_signals)
        self.system_tray = SystemTray(self.qt_app, self.main_window, self)
        self.system_tray.tracking_toggled.connect(self.toggle_tracking)
        self.system_tray.quit_requested.connect(self.quit)
        self._setup_hotkeys()
        self._ui_initialized = True
    
    def _setup_hotkeys(self):
        """Register global hotkeys."""
        try:
            from airmotion.utils.hotkeys import HotkeyManager
            self.hotkey_manager = HotkeyManager()
            
            hotkeys = self.config.get("hotkeys", {})
            
            if "toggle_tracking" in hotkeys:
                self.hotkey_manager.register(
                    hotkeys["toggle_tracking"], self.toggle_tracking
                )
            if "quit" in hotkeys:
                self.hotkey_manager.register(hotkeys["quit"], self.quit)
            
            self.hotkey_manager.start()
            logger.info("Global hotkeys registered")
        except Exception as e:
            logger.warning(f"Could not setup hotkeys: {e}")
    
    def _run_headless(self) -> int:
        """Run in headless mode (no UI)."""
        logger.info("Running in headless mode")
        
        # Initialize gesture history
        from airmotion.gestures.gesture_history import GestureHistory
        self.gesture_history = GestureHistory()
        
        self.processing_thread = ProcessingThread(self)
        self.processing_thread.start()
        
        # Setup hotkeys
        self._setup_hotkeys()
        
        print(f"\n  {APP_NAME} v{APP_VERSION} — Headless Mode")
        print(f"  Press Ctrl+C to stop\n")
        
        try:
            while self.processing_thread.is_alive():
                self.processing_thread.join(timeout=1.0)
        except KeyboardInterrupt:
            print("\n  Shutting down...")
        
        self._cleanup()
        return 0
    
    def toggle_tracking(self):
        """Toggle gesture tracking on/off."""
        current = self.config.get("tracking_enabled")
        self.config.set("tracking_enabled", not current)
        
        status = "enabled" if not current else "disabled"
        logger.info(f"Tracking {status}")
        
        if self.ui_signals:
            self.ui_signals.status_changed.emit("active" if not current else "paused")
        
        if self.system_tray:
            self.system_tray.show_notification(f"Tracking {status}")
    
    def quit(self):
        """Clean shutdown of the application."""
        logger.info("Quit requested")
        self._cleanup()
        if self.qt_app:
            self.qt_app.quit()
    
    def _cleanup(self):
        """Clean up all resources."""
        if self._cleanup_done:
            return
        self._cleanup_done = True

        logger.info("Cleaning up...")
        
        # Stop processing
        if self.processing_thread and self.processing_thread.is_alive():
            self.processing_thread.stop()
            
        # Stop mouse interpolator
        if self.mouse_controller:
            try:
                self.mouse_controller.stop_interpolator()
            except Exception:
                pass
        
        # Stop hotkeys
        if self.hotkey_manager:
            try:
                self.hotkey_manager.stop()
            except Exception:
                pass
        
        # Save config
        self.config.save()
        
        # Save gesture history
        if self.gesture_history:
            try:
                self.gesture_history.save_stats()
            except Exception:
                pass
        
        logger.info("Cleanup complete")
