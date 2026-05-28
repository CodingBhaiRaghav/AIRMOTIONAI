"""
AirMotion AI — Main Entry Point.

Launches the application with proper error handling,
argument parsing, and crash recovery.

Usage:
    python main.py              # Normal launch
    python main.py --debug      # Debug mode with verbose logging
    python main.py --no-gui     # Headless mode (tracking only, no UI)
    python main.py --camera 1   # Use camera index 1
    python main.py --profile low  # Force performance profile
"""

import sys
import os
import argparse
import traceback

# Ensure project root is on path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


def parse_args():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        prog="AirMotion AI",
        description="Futuristic Hand Gesture Control System",
    )
    parser.add_argument(
        "--debug", action="store_true",
        help="Enable debug mode with verbose logging",
    )
    parser.add_argument(
        "--no-gui", action="store_true",
        help="Run in headless mode (tracking only, no UI window)",
    )
    parser.add_argument(
        "--camera", type=int, default=None,
        help="Camera device index (default: from config or 0)",
    )
    parser.add_argument(
        "--profile", type=str, choices=["low", "medium", "high"],
        default=None,
        help="Force a performance profile",
    )
    parser.add_argument(
        "--reset-config", action="store_true",
        help="Reset all settings to defaults",
    )
    return parser.parse_args()


def setup_dpi_awareness():
    """Enable DPI awareness on Windows for crisp rendering."""
    try:
        import ctypes
        # Per-monitor DPI awareness (Windows 10+)
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            # Fallback to system DPI awareness
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def check_dependencies():
    """Verify all required packages are installed."""
    missing = []
    packages = {
        "cv2": "opencv-python",
        "mediapipe": "mediapipe",
        "numpy": "numpy",
        "PySide6": "PySide6",
    }
    for module, pip_name in packages.items():
        try:
            __import__(module)
        except ImportError:
            missing.append(pip_name)
    
    if missing:
        print(f"\n  [ERROR] Missing required packages: {', '.join(missing)}")
        print(f"  Run: pip install {' '.join(missing)}")
        print(f"  Or run setup.bat to install all dependencies.\n")
        sys.exit(1)


def setup_crash_handler():
    """Set up global exception handler for crash recovery."""
    def exception_handler(exc_type, exc_value, exc_tb):
        # Don't catch keyboard interrupt
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_tb)
            return
        
        error_msg = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        
        # Log to file
        try:
            from airmotion.constants import APP_DATA_DIR
            os.makedirs(APP_DATA_DIR, exist_ok=True)
            crash_file = os.path.join(APP_DATA_DIR, "crash.log")
            with open(crash_file, "a", encoding="utf-8") as f:
                import datetime
                f.write(f"\n{'='*60}\n")
                f.write(f"Crash at {datetime.datetime.now().isoformat()}\n")
                f.write(error_msg)
        except Exception:
            pass
        
        # Print to console
        print(f"\n{'='*60}")
        print(f"  AirMotion AI — Unhandled Exception")
        print(f"{'='*60}")
        print(error_msg)
        print(f"  Crash log saved to: %APPDATA%/AirMotion/crash.log")
        print(f"{'='*60}\n")
        
        # Try to show error dialog
        try:
            from PySide6.QtWidgets import QMessageBox, QApplication
            app = QApplication.instance()
            if app:
                QMessageBox.critical(
                    None, "AirMotion AI — Error",
                    f"An unexpected error occurred:\n\n{exc_type.__name__}: {exc_value}\n\n"
                    f"Please check crash.log for details."
                )
        except Exception:
            pass
    
    sys.excepthook = exception_handler


def main():
    """Main application entry point."""
    args = parse_args()
    
    # Check dependencies first
    check_dependencies()
    
    # Setup DPI awareness before creating QApplication
    setup_dpi_awareness()
    
    # Setup crash handler
    setup_crash_handler()
    
    # Initialize logging
    from airmotion.utils.logger import setup_logger
    log_level = "DEBUG" if args.debug else "INFO"
    logger = setup_logger("airmotion", log_level)
    logger.info("=" * 50)
    logger.info("AirMotion AI starting...")
    logger.info("=" * 50)
    
    # Load/reset config
    from airmotion.config import Config
    config = Config.instance()
    
    if args.reset_config:
        config.reset()
        logger.info("Configuration reset to defaults")
    
    # Apply command-line overrides
    if args.camera is not None:
        config.set("camera_id", args.camera)
    if args.profile is not None:
        config.apply_performance_profile(args.profile)
        logger.info(f"Performance profile set to: {args.profile}")
    
    if args.debug:
        config.set("show_fps", True, save=False)
    
    # Create and run the application
    from airmotion.app import AirMotionApp
    
    app = AirMotionApp(
        debug=args.debug,
        headless=args.no_gui,
    )
    
    exit_code = app.run()
    
    logger.info("AirMotion AI shut down cleanly")
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
