"""Tests for text injection logic."""
import sys
from pathlib import Path
from unittest.mock import MagicMock, call, patch

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "whisper_ptt"))

from config import AppConfig, InjectionConfig


def _cfg(method="clipboard", delay_ms=50):
    return AppConfig(injection=InjectionConfig(method=method, clipboard_restore_delay_ms=delay_ms))


def test_inject_empty_string_is_noop():
    from inject import inject_text
    with patch("inject._inject_clipboard") as mock_clip, \
         patch("inject._inject_keyboard") as mock_kb:
        inject_text("", _cfg())
        mock_clip.assert_not_called()
        mock_kb.assert_not_called()


def test_inject_routes_to_clipboard():
    from inject import inject_text
    with patch("inject._inject_clipboard") as mock_clip:
        inject_text("hello", _cfg(method="clipboard"))
        mock_clip.assert_called_once_with("hello", _cfg(method="clipboard"))


def test_inject_routes_to_keyboard():
    from inject import inject_text
    with patch("inject._inject_keyboard") as mock_kb:
        inject_text("hello", _cfg(method="keyboard_write"))
        mock_kb.assert_called_once_with("hello")


def test_clipboard_inject_restores_original():
    from inject import _inject_clipboard
    with patch("inject.pyperclip.paste", return_value="original"), \
         patch("inject.pyperclip.copy") as mock_copy, \
         patch("inject.pyautogui.hotkey"), \
         patch("inject.time.sleep"):
        _inject_clipboard("new text", _cfg())
        calls = [c.args[0] for c in mock_copy.call_args_list]
        assert calls[0] == "new text"
        assert calls[1] == "original"


def test_clipboard_inject_falls_back_to_keyboard_on_failure():
    from inject import _inject_clipboard
    with patch("inject.pyperclip.paste", return_value=""), \
         patch("inject.pyperclip.copy", side_effect=Exception("no clipboard")), \
         patch("inject._inject_keyboard") as mock_kb:
        _inject_clipboard("fallback text", _cfg())
        mock_kb.assert_called_once_with("fallback text")
