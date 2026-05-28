"""
AirMotion AI — Sound Effects & System Audio Control.

Provides :class:`SoundManager` for gesture-feedback beeps and system
volume manipulation via the Windows Core Audio API.

All audio operations are **non-blocking** (they run in background threads)
and wrapped in ``try/except`` so a missing sound-card or driver issue
will *never* crash the application.

Usage::

    from airmotion.utils.audio import SoundManager

    snd = SoundManager()
    snd.play("click")

    from airmotion.utils.audio import get_system_volume, set_system_volume
    vol = get_system_volume()     # 0.0 – 1.0
    set_system_volume(0.75)
"""

from __future__ import annotations

import ctypes
import subprocess
import threading
import winsound
from typing import Dict, Optional, Tuple

from airmotion.config import Config

# ─── Lazy logger ────────────────────────────────────────────────────────
_log = None


def _get_log():
    global _log
    if _log is None:
        from airmotion.utils.logger import get_logger
        _log = get_logger(__name__)
    return _log


# ─── Sound Definitions ─────────────────────────────────────────────────
# Each entry is (frequency_hz, duration_ms).  Multiple tones can be
# chained for richer feedback.

SoundSpec = list[Tuple[int, int]]

_SOUNDS: Dict[str, SoundSpec] = {
    "click":             [(1200, 30)],
    "scroll":            [(800, 20)],
    "gesture_detected":  [(880, 50), (1100, 50)],
    "error":             [(400, 150), (300, 150)],
    "startup":           [(660, 80), (880, 80), (1100, 100)],
    "notification":      [(1000, 60), (1200, 80)],
    "drag_start":        [(600, 40), (900, 60)],
    "drag_end":          [(900, 40), (600, 60)],
    "volume_up":         [(700, 30), (900, 30), (1100, 30)],
    "volume_down":       [(1100, 30), (900, 30), (700, 30)],
}


# ─── SoundManager ──────────────────────────────────────────────────────

class SoundManager:
    """Non-blocking, config-aware sound-effect player.

    Sounds are generated programmatically via :func:`winsound.Beep` so no
    external audio files are required.

    The manager respects the ``sound_effects`` flag in :class:`Config`:
    if the user has disabled sound effects, :meth:`play` becomes a no-op.
    """

    def __init__(self) -> None:
        self._enabled: bool = True
        # Pull initial state from config
        try:
            self._enabled = bool(Config.instance().get("sound_effects", False))
        except Exception:  # noqa: BLE001
            self._enabled = False

    # ── Properties ───────────────────────────────────────────────────

    @property
    def enabled(self) -> bool:
        """Whether sound effects are currently active."""
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool) -> None:
        self._enabled = value

    def refresh_from_config(self) -> None:
        """Re-read the ``sound_effects`` flag from :class:`Config`."""
        try:
            self._enabled = bool(Config.instance().get("sound_effects", False))
        except Exception:  # noqa: BLE001
            pass

    # ── Playback ─────────────────────────────────────────────────────

    def play(self, sound_name: str) -> None:
        """Play a named sound asynchronously.

        Parameters
        ----------
        sound_name:
            One of the keys in the built-in sound definitions
            (``"click"``, ``"scroll"``, ``"gesture_detected"``, etc.).
            Unknown names are silently ignored.
        """
        if not self._enabled:
            return

        spec = _SOUNDS.get(sound_name)
        if spec is None:
            return

        t = threading.Thread(target=self._play_tones, args=(spec,), daemon=True)
        t.start()

    def play_custom(self, frequency: int, duration_ms: int) -> None:
        """Play an arbitrary single tone asynchronously."""
        if not self._enabled:
            return
        t = threading.Thread(
            target=self._play_tones,
            args=([(frequency, duration_ms)],),
            daemon=True,
        )
        t.start()

    # ── Internal ─────────────────────────────────────────────────────

    @staticmethod
    def _play_tones(spec: SoundSpec) -> None:
        """Blocking helper executed on a worker thread."""
        for freq, dur in spec:
            try:
                winsound.Beep(freq, dur)
            except RuntimeError:
                # winsound.Beep can fail on systems without a PC speaker
                break
            except Exception:  # noqa: BLE001
                break


# ─── System Volume Control ─────────────────────────────────────────────
# Primary method: Windows Core Audio API via comtypes.
# Fallback: ctypes SendInput with VK_VOLUME_UP / VK_VOLUME_DOWN.

def _get_audio_endpoint():
    """Return the ``IAudioEndpointVolume`` COM interface for the default
    playback device, or ``None`` on failure.
    """
    try:
        import comtypes  # noqa: F811
        from comtypes import CLSCTX_ALL
        from ctypes import POINTER, cast

        # Import the MMDevice API
        comtypes.CoInitialize()

        # GUID definitions
        CLSID_MMDeviceEnumerator = comtypes.GUID("{BCDE0395-E52F-467C-8E3D-C4579291692E}")
        IID_IAudioEndpointVolume = comtypes.GUID("{5CDF2C82-841E-4546-9722-0CF74078229A}")

        # Interfaces
        class IMMDevice(comtypes.IUnknown):
            _iid_ = comtypes.GUID("{D666063F-1587-4E43-81F1-B948E807363F}")
            _methods_ = [
                comtypes.COMMETHOD([], comtypes.HRESULT, "Activate",
                    (["in"], POINTER(comtypes.GUID), "iid"),
                    (["in"], ctypes.c_uint32, "dwClsCtx"),
                    (["in"], ctypes.c_void_p, "pActivationParams"),
                    (["out", "retval"], POINTER(ctypes.c_void_p), "ppInterface"),
                ),
            ]

        class IMMDeviceEnumerator(comtypes.IUnknown):
            _iid_ = comtypes.GUID("{A95664D2-9614-4F35-A746-DE8DB63617E6}")
            _methods_ = [
                comtypes.COMMETHOD([], comtypes.HRESULT, "GetDefaultAudioEndpoint",
                    (["in"], ctypes.c_uint32, "dataFlow"),
                    (["in"], ctypes.c_uint32, "role"),
                    (["out", "retval"], POINTER(POINTER(IMMDevice)), "ppDevice"),
                ),
            ]

        # Create the enumerator
        enumerator = comtypes.CoCreateInstance(
            CLSID_MMDeviceEnumerator,
            IMMDeviceEnumerator,
            clsctx=CLSCTX_ALL,
        )

        # Get default render device (eRender=0, eMultimedia=1)
        device = enumerator.GetDefaultAudioEndpoint(0, 1)

        # Activate IAudioEndpointVolume
        ptr = ctypes.c_void_p()
        device.Activate(
            ctypes.byref(IID_IAudioEndpointVolume),
            CLSCTX_ALL,
            None,
            ctypes.byref(ptr),
        )

        # We need the pycaw library for a clean interface; however, since
        # we're going low-level, we'll use the raw vtable.
        return ptr
    except Exception:  # noqa: BLE001
        return None


def get_system_volume() -> Optional[float]:
    """Return the current system master volume as 0.0 – 1.0.

    Uses the Windows Core Audio API.  Returns ``None`` if the volume
    cannot be determined.
    """
    try:
        # Prefer pycaw if available (it wraps comtypes cleanly)
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
        from comtypes import cast, POINTER

        devices = AudioUtilities.GetSpeakers()
        interface = devices.Activate(
            IAudioEndpointVolume._iid_, 0x17, None  # CLSCTX_ALL = 0x17
        )
        volume = cast(interface, POINTER(IAudioEndpointVolume))
        return volume.GetMasterVolumeLevelScalar()
    except Exception:  # noqa: BLE001
        pass

    # Fallback: use PowerShell to query volume (slow but reliable)
    try:
        result = subprocess.run(
            [
                "powershell", "-NoProfile", "-Command",
                "(Get-AudioDevice -PlaybackVolume).Volume",
            ],
            capture_output=True, text=True, timeout=5,
        )
        if result.returncode == 0 and result.stdout.strip():
            return float(result.stdout.strip()) / 100.0
    except Exception:  # noqa: BLE001
        pass

    return None


def set_system_volume(level: float) -> bool:
    """Set the system master volume.

    Parameters
    ----------
    level : float
        Desired volume as 0.0 – 1.0.

    Returns
    -------
    bool
        ``True`` on success.
    """
    level = max(0.0, min(1.0, level))

    # Prefer pycaw
    try:
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
        from comtypes import cast, POINTER

        devices = AudioUtilities.GetSpeakers()
        interface = devices.Activate(
            IAudioEndpointVolume._iid_, 0x17, None
        )
        volume = cast(interface, POINTER(IAudioEndpointVolume))
        volume.SetMasterVolumeLevelScalar(level, None)
        return True
    except Exception:  # noqa: BLE001
        pass

    # Fallback: send VK_VOLUME keystrokes to approximate the target level
    return _set_volume_via_keystrokes(level)


def step_volume(direction: int, steps: int = 2) -> None:
    """Nudge system volume up or down using virtual key-presses.

    Parameters
    ----------
    direction : int
        Positive = volume up, negative = volume down.
    steps : int
        Number of key-press events (each ≈ 2 % change).
    """
    vk = 0xAF if direction > 0 else 0xAE  # VK_VOLUME_UP / VK_VOLUME_DOWN
    for _ in range(steps):
        _send_vk(vk)


# ─── TTS (best-effort) ─────────────────────────────────────────────────

def speak(text: str) -> None:
    """Speak *text* using Windows SAPI via PowerShell.

    This is entirely optional — if the TTS subsystem is unavailable the
    call silently does nothing.  Runs asynchronously.
    """
    config = Config.instance()
    if not config.get("voice_feedback", False):
        return

    def _do_speak():
        try:
            # Sanitise input to prevent PowerShell injection
            safe = text.replace("'", "''").replace('"', '""')
            subprocess.run(
                [
                    "powershell", "-NoProfile", "-Command",
                    f"Add-Type -AssemblyName System.Speech;"
                    f"$s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
                    f"$s.Rate = 2;"
                    f"$s.Speak('{safe}');"
                ],
                capture_output=True, timeout=10,
            )
        except Exception:  # noqa: BLE001
            pass

    t = threading.Thread(target=_do_speak, daemon=True)
    t.start()


# ─── Internal helpers ───────────────────────────────────────────────────

def _send_vk(vk_code: int) -> None:
    """Send a single virtual key-press + release via SendInput."""
    try:
        KEYEVENTF_KEYUP = 0x0002
        INPUT_KEYBOARD = 1

        class KEYBDINPUT(ctypes.Structure):
            _fields_ = [
                ("wVk",         ctypes.c_ushort),
                ("wScan",       ctypes.c_ushort),
                ("dwFlags",     ctypes.c_ulong),
                ("time",        ctypes.c_ulong),
                ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
            ]

        class INPUT(ctypes.Structure):
            class _INPUT(ctypes.Union):
                _fields_ = [("ki", KEYBDINPUT)]
            _fields_ = [
                ("type", ctypes.c_ulong),
                ("ii",   _INPUT),
            ]

        extra = ctypes.c_ulong(0)
        # Key down
        inp_down = INPUT()
        inp_down.type = INPUT_KEYBOARD
        inp_down.ii.ki = KEYBDINPUT(vk_code, 0, 0, 0, ctypes.pointer(extra))
        # Key up
        inp_up = INPUT()
        inp_up.type = INPUT_KEYBOARD
        inp_up.ii.ki = KEYBDINPUT(vk_code, 0, KEYEVENTF_KEYUP, 0, ctypes.pointer(extra))

        ctypes.windll.user32.SendInput(  # type: ignore[attr-defined]
            2,
            ctypes.byref((INPUT * 2)(inp_down, inp_up)),
            ctypes.sizeof(INPUT),
        )
    except Exception:  # noqa: BLE001
        pass


def _set_volume_via_keystrokes(target: float) -> bool:
    """Approximate volume level via VK_VOLUME key-presses.

    This is imprecise but works without COM.
    """
    try:
        # Each VK_VOLUME_UP/DOWN press changes volume by ~2%.
        # We mute first, then press UP the right number of times.
        VK_VOLUME_MUTE = 0xAD
        VK_VOLUME_UP = 0xAF
        _send_vk(VK_VOLUME_MUTE)  # mute (toggles to 0 if unmuted)
        _send_vk(VK_VOLUME_MUTE)  # unmute (back to previous) — not reliable

        # A more reliable approach: just nudge towards target
        steps = int(target * 50)  # 50 steps ≈ 100%
        for _ in range(50):  # press down to 0
            _send_vk(0xAE)
        for _ in range(steps):
            _send_vk(VK_VOLUME_UP)
        return True
    except Exception:  # noqa: BLE001
        return False
