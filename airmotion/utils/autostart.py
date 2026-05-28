"""
AirMotion AI — Windows Auto-Start Management.

Manages a per-user registry entry under
``HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run``
so that AirMotion AI can optionally launch at Windows login.

All functions use the built-in :mod:`winreg` module — no extra
dependencies are required.

Usage::

    from airmotion.utils.autostart import (
        enable_autostart,
        disable_autostart,
        is_autostart_enabled,
    )

    if not is_autostart_enabled():
        enable_autostart()
"""

from __future__ import annotations

import os
import sys
import winreg
from typing import Optional

from airmotion.constants import APP_NAME

# ─── Lazy logger ────────────────────────────────────────────────────────
_log = None


def _get_log():
    global _log
    if _log is None:
        from airmotion.utils.logger import get_logger
        _log = get_logger(__name__)
    return _log


# ─── Registry path ─────────────────────────────────────────────────────
_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
_VALUE_NAME = APP_NAME  # "AirMotion AI"


# ─── Helpers ────────────────────────────────────────────────────────────

def _get_project_root() -> str:
    """Return the project root directory.

    Strategy:
    1. Walk up from this file to find the folder that contains
       ``run.bat`` or ``main.py``.
    2. Fall back to the current working directory.
    """
    current = os.path.dirname(os.path.abspath(__file__))
    # utils/ → airmotion/ → project root
    candidate = os.path.normpath(os.path.join(current, os.pardir, os.pardir))
    if os.path.isfile(os.path.join(candidate, "run.bat")):
        return candidate
    if os.path.isfile(os.path.join(candidate, "main.py")):
        return candidate
    return os.getcwd()


def _build_launch_command() -> str:
    """Build the shell command stored in the registry value.

    Prefers ``run.bat`` (it activates the venv).  Falls back to
    ``pythonw main.py`` for a windowless launch.
    """
    root = _get_project_root()

    run_bat = os.path.join(root, "run.bat")
    if os.path.isfile(run_bat):
        # Use cmd /c so the batch file runs in a hidden console
        return f'cmd /c "cd /d {root} && start /min "" run.bat"'

    main_py = os.path.join(root, "main.py")
    if os.path.isfile(main_py):
        pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        if not os.path.isfile(pythonw):
            pythonw = sys.executable  # fall back to python.exe
        return f'"{pythonw}" "{main_py}"'

    # Last resort
    return f'"{sys.executable}" -m airmotion'


# ─── Public API ─────────────────────────────────────────────────────────

def enable_autostart() -> bool:
    """Add an auto-start registry entry for AirMotion AI.

    Returns
    -------
    bool
        ``True`` if the entry was created successfully.
    """
    log = _get_log()
    command = _build_launch_command()
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE
        ) as key:
            winreg.SetValueEx(key, _VALUE_NAME, 0, winreg.REG_SZ, command)
        log.info("Auto-start enabled: %s", command)
        return True
    except PermissionError:
        log.warning("Permission denied writing auto-start registry key")
        return False
    except OSError as exc:
        log.error("Failed to enable auto-start: %s", exc)
        return False


def disable_autostart() -> bool:
    """Remove the auto-start registry entry.

    Returns
    -------
    bool
        ``True`` if the entry was removed (or did not exist).
    """
    log = _get_log()
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE
        ) as key:
            try:
                winreg.DeleteValue(key, _VALUE_NAME)
                log.info("Auto-start disabled")
            except FileNotFoundError:
                log.debug("Auto-start entry did not exist — nothing to remove")
        return True
    except PermissionError:
        log.warning("Permission denied removing auto-start registry key")
        return False
    except OSError as exc:
        log.error("Failed to disable auto-start: %s", exc)
        return False


def is_autostart_enabled() -> bool:
    """Check whether an auto-start registry entry exists.

    Returns
    -------
    bool
        ``True`` if the ``Run`` key contains an entry for AirMotion AI.
    """
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_QUERY_VALUE
        ) as key:
            value, reg_type = winreg.QueryValueEx(key, _VALUE_NAME)
            return bool(value)
    except FileNotFoundError:
        return False
    except OSError:
        return False


def get_autostart_command() -> Optional[str]:
    """Return the command currently stored in the registry, or ``None``.

    Useful for diagnostics and the settings UI.
    """
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_QUERY_VALUE
        ) as key:
            value, _ = winreg.QueryValueEx(key, _VALUE_NAME)
            return str(value)
    except (FileNotFoundError, OSError):
        return None
