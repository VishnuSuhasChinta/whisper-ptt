import logging
import time

import pyautogui
import pyperclip

from config import AppConfig

log = logging.getLogger(__name__)


def inject_text(text: str, cfg: AppConfig) -> None:
    if not text:
        return
    if cfg.injection.method == "clipboard":
        _inject_clipboard(text, cfg)
    else:
        _inject_keyboard(text)


def _inject_clipboard(text: str, cfg: AppConfig) -> None:
    delay = cfg.injection.clipboard_restore_delay_ms / 1000.0
    try:
        original = pyperclip.paste()
    except Exception:
        original = ""
    try:
        pyperclip.copy(text)
        time.sleep(delay)
        pyautogui.hotkey("ctrl", "v")
        time.sleep(delay)
        pyperclip.copy(original)
        log.debug("Injected via clipboard: %r", text[:60])
    except Exception as exc:
        log.warning("Clipboard inject failed (%s) — trying keyboard.write", exc)
        _inject_keyboard(text)


def _inject_keyboard(text: str) -> None:
    import keyboard
    keyboard.write(text, delay=0.01)
    log.debug("Injected via keyboard.write: %r", text[:60])
