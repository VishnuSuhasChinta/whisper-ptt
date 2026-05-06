"""Tests for AudioCapture buffer logic (no hardware required)."""
import queue
import sys
import threading
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "whisper_ptt"))

from config import AppConfig, AudioConfig


def _make_capture(work_queue=None, state_cb=None, samplerate=16000, max_duration=5):
    cfg = AppConfig(audio=AudioConfig(samplerate=samplerate, max_duration_seconds=max_duration))
    work_queue = work_queue or queue.Queue()
    state_cb = state_cb or (lambda s: None)

    with patch("sounddevice.InputStream"):
        from audio import AudioCapture
        cap = AudioCapture(cfg, work_queue, state_cb)
    return cap


def test_start_recording_sets_flag():
    states = []
    cap = _make_capture(state_cb=states.append)
    cap.start_recording()
    assert cap._recording is True
    assert "RECORDING" in states


def test_stop_recording_when_not_recording_is_noop():
    work_queue = queue.Queue()
    cap = _make_capture(work_queue=work_queue)
    cap.stop_recording()  # should not raise or enqueue anything
    assert work_queue.empty()


def test_double_start_does_not_duplicate():
    states = []
    cap = _make_capture(state_cb=states.append)
    cap.start_recording()
    cap.start_recording()  # second call should be ignored
    assert states.count("RECORDING") == 1


def test_stop_recording_enqueues_audio():
    work_queue = queue.Queue()
    cap = _make_capture(work_queue=work_queue)
    cap.start_recording()

    # Simulate two audio chunks arriving via callback
    chunk = np.zeros((1024, 1), dtype="float32")
    cap._callback(chunk, 1024, None, None)
    cap._callback(chunk, 1024, None, None)

    cap.stop_recording(use_agent=False)

    assert not work_queue.empty()
    audio, use_agent = work_queue.get_nowait()
    assert isinstance(audio, np.ndarray)
    assert audio.shape == (2048,)
    assert use_agent is False


def test_stop_recording_empty_buffer_signals_idle():
    states = []
    work_queue = queue.Queue()
    cap = _make_capture(work_queue=work_queue, state_cb=states.append)
    cap.start_recording()
    cap.stop_recording()  # no audio chunks added

    assert work_queue.empty()
    assert states[-1] == "IDLE"


def test_callback_ignores_data_when_not_recording():
    work_queue = queue.Queue()
    cap = _make_capture(work_queue=work_queue)
    chunk = np.ones((512, 1), dtype="float32")
    cap._callback(chunk, 512, None, None)  # not recording — should be ignored
    assert cap._chunks == []


def test_use_agent_flag_propagates():
    work_queue = queue.Queue()
    cap = _make_capture(work_queue=work_queue)
    cap.start_recording()
    chunk = np.zeros((100, 1), dtype="float32")
    cap._callback(chunk, 100, None, None)
    cap.stop_recording(use_agent=True)

    _, use_agent = work_queue.get_nowait()
    assert use_agent is True
