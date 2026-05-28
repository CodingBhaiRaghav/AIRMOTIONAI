<p align="center">
  <img src="airmotion/assets/icons/logo.png" alt="AirMotion AI" width="120" />
</p>

<h1 align="center">AirMotion AI</h1>

<p align="center">
  <b>Futuristic Hand Gesture Control for Windows</b><br>
  Control your PC with nothing but your hand — no special hardware required.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.10%2B-blue?logo=python" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/platform-Windows%2010%2F11-0078D4?logo=windows" alt="Windows 10/11" />
  <img src="https://img.shields.io/badge/license-MIT-green" alt="MIT License" />
  <img src="https://img.shields.io/badge/version-1.0.0-purple" alt="v1.0.0" />
</p>

---

## ✨ Features

- **Real-Time Hand Tracking** — MediaPipe-powered 21-landmark detection at 30+ FPS on CPU.
- **Full Mouse Emulation** — Move the cursor, click, double-click, right-click, scroll, and drag — all by hand gestures.
- **Multi-Gesture Recognition** — 15+ distinct gestures including pinch, swipe, grab, open palm, thumbs up/down, and victory sign.
- **One-Euro Filtering** — Silky-smooth cursor movement with near-zero latency.
- **Multi-Monitor Support** — Seamlessly control across all connected displays.
- **Global Hotkeys** — Toggle tracking, show/hide UI, and calibrate with keyboard shortcuts.
- **Futuristic UI** — Dark glassmorphism theme built with PySide6, complete with live camera preview, skeleton overlay, and FPS counter.
- **Performance Profiles** — Power Saver, Balanced, and Performance modes to suit any hardware.
- **Sound Feedback** — Distinct audio tones for each gesture type (optional).
- **Auto-Start** — Optionally launch at Windows login via a single toggle.
- **Zero GPU Required** — Runs entirely on CPU; no CUDA, no OpenCL.

---

## 📋 System Requirements

| Requirement | Minimum | Recommended |
|---|---|---|
| **OS** | Windows 10 (1903+) | Windows 11 |
| **Python** | 3.10 | 3.11 – 3.12 |
| **CPU** | Dual-core, 1.8 GHz | Quad-core, 2.5 GHz+ |
| **RAM** | 4 GB | 8 GB |
| **Webcam** | 480p USB / built-in | 720p+ |
| **Disk** | 500 MB | 1 GB |

---

## 🚀 Quick Start

```
1.  git clone https://github.com/airmotion/airmotion-ai.git
    cd airmotion-ai

2.  setup.bat          ← creates venv & installs dependencies

3.  run.bat            ← launches AirMotion AI
```

That's it — hold your hand in front of the webcam and move!

---

## 🔧 Manual Setup

If you prefer to set things up manually:

```bash
# 1. Create a virtual environment
python -m venv venv
venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run
python main.py
```

### Dependencies (installed automatically)

| Package | Purpose |
|---|---|
| `mediapipe` | Hand landmark detection |
| `opencv-python` | Camera capture & image processing |
| `PySide6` | Desktop GUI framework |
| `numpy` | Numerical computing |
| `pynput` | Global keyboard hotkeys |
| `comtypes` | Windows audio COM interfaces |
| `screen-brightness-control` | Brightness adjustment |

---

## 🤚 Gesture Reference

| Gesture | Action | Description |
|---|---|---|
| ☝️ **Point** (index finger) | Move cursor | Extend only the index finger — cursor follows your fingertip |
| 🤏 **Pinch** (thumb + index) | Left click | Bring thumb and index finger tips together |
| 🤏🤏 **Double Pinch** | Double click | Pinch twice within 0.4 s |
| 🤏 **Middle Pinch** (thumb + middle) | Right click | Bring thumb and middle finger tips together |
| ✌️ **Victory / Peace** | Screenshot | Raise index + middle fingers |
| 🖐️ **Open Palm** (hold 1 s) | Pause / Resume tracking | Show all five fingers, hold still |
| ✊ **Grab** (closed fist) | Toggle tracking | Close all fingers into a fist |
| 👍 **Thumbs Up** | Volume up | Classic thumbs-up gesture |
| 👎 **Thumbs Down** | Volume down | Invert the thumbs-up |
| 👆 **Scroll** (index + middle) | Scroll up / down | Extend index + middle, move hand up or down |
| 👈 **Swipe Left** | Media previous | Quick hand swipe to the left |
| 👉 **Swipe Right** | Media next | Quick hand swipe to the right |
| ✊→🖐️ **Drag** | Click & drag | Pinch and hold > 0.3 s, then move |
| 🖖 **Three Fingers** | *(configurable)* | Extend index + middle + ring |

> **Tip:** All gesture-to-action mappings are fully customisable in the **Settings** panel.

---

## ⌨️ Default Hotkeys

| Shortcut | Action |
|---|---|
| `Ctrl + Alt + G` | Toggle gesture tracking on/off |
| `Ctrl + Alt + H` | Show / hide the UI window |
| `Ctrl + Alt + C` | Start calibration |
| `Ctrl + Alt + Q` | Quit AirMotion AI |

Hotkeys can be changed in **Settings → Hotkeys**.

---

## ⚙️ Settings

Open the **Settings** panel from the sidebar to configure:

| Section | Options |
|---|---|
| **General** | Auto-start, minimize to tray, language |
| **Camera** | Camera device, resolution, mirror flip |
| **Tracking** | Detection / tracking confidence, max hands |
| **Cursor** | Sensitivity (0.1 – 3.0), smoothing, dead zone |
| **Gestures** | Enable / disable individual gestures, remap actions |
| **Audio** | Sound effects toggle, voice feedback, volume |
| **Performance** | Profile selector (Power Saver / Balanced / Performance) |
| **Hotkeys** | Rebind global keyboard shortcuts |

All settings are persisted in `%APPDATA%\AirMotion\config.json`.

---

## 🏎️ Performance Tips

<details>
<summary><b>Running on a low-end laptop?</b></summary>

1. **Switch to Power Saver** profile in Settings → Performance.
2. **Disable camera preview** — saves CPU cycles spent on rendering.
3. **Lower camera resolution** to 480 × 360.
4. **Close other camera apps** — only one app can hold the camera at a time.
5. **Disable skeleton overlay** — reduces rendering workload.
6. **Use model complexity 0** (Lite) — already the default.
7. **Keep the webcam well-lit** — MediaPipe tracks faster with clear frames.

</details>

<details>
<summary><b>Getting dropped frames?</b></summary>

- Check **Task Manager** for CPU usage.  AirMotion should use < 15 % on a modern quad-core.
- Ensure your webcam isn't running at a higher resolution than configured.
- Reduce `process_every_n_frames` in the Low performance profile to skip alternate frames.

</details>

---

## 🏗️ Architecture

```
airmotion/
├── __init__.py
├── constants.py           # All magic numbers, thresholds, colors
├── config.py              # Singleton JSON-backed config manager
├── core/                  # Camera capture, hand tracking, cursor control
├── gestures/              # Gesture recognition & action dispatch
├── ui/                    # PySide6 GUI (main window, settings, tray)
└── utils/
    ├── logger.py          # Rotating file + colored console logging
    ├── hotkeys.py         # Global hotkey manager (pynput)
    ├── screen_utils.py    # Multi-monitor DPI-aware screen utilities
    ├── audio.py           # Sound effects & system volume control
    └── autostart.py       # Windows registry auto-start management
```

**Data flow:**

```
Webcam → OpenCV capture → MediaPipe hands → Landmark extraction
  → Gesture classifier → Action dispatcher → OS input (mouse / keys)
  → One-Euro filter → Cursor movement
```

---

## 🐛 Troubleshooting

| Problem | Solution |
|---|---|
| **"Camera not found"** | Check that your webcam is connected and not in use by another app. Try changing `camera_id` in Settings. |
| **Cursor is jittery** | Increase the **Smoothing** slider.  Ensure good, even lighting on your hand. |
| **Cursor moves in wrong direction** | Toggle **Camera Flip** (mirror) in Settings → Camera. |
| **Clicks are too sensitive** | Raise the **Pinch Threshold** in Settings → Gestures. |
| **App won't start** | Run `setup.bat` again.  Check the log at `%APPDATA%\AirMotion\airmotion.log`. |
| **High CPU usage** | Switch to the **Power Saver** performance profile. |
| **Hotkeys don't work** | Some keys may conflict with other apps.  Try a different combination. |
| **No sound effects** | Enable **Sound Effects** in Settings → Audio.  Ensure your speakers are on. |
| **Multi-monitor cursor jumps** | AirMotion maps to the primary monitor by default.  Enable *virtual desktop mapping* in Settings → Cursor. |

---

## 📁 File Locations

| File | Path |
|---|---|
| Config | `%APPDATA%\AirMotion\config.json` |
| Logs | `%APPDATA%\AirMotion\airmotion.log` |
| Performance Log | `%APPDATA%\AirMotion\performance.log` |

---

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

```
MIT License

Copyright (c) 2025 AirMotion Team

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

---

<p align="center">
  Built with ❤️ by the AirMotion Team
</p>
#   a i r m o t i o n - a i  
 #   a i r m o t i o n - a i  
 #   A I R M O T I O N A I  
 #   A I R M O T I O N A I  
 #   A I R M O T I O N A I  
 #   A I R M O T I O N A I  
 