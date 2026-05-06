import logging
import queue
import threading
from collections.abc import Callable
from typing import Any

import numpy as np
import sounddevice as sd

from config import AppConfig

log = logging.getLogger(__name__)


class AudioCapture:
    def __init__(
        self,
        cfg: AppConfig,
        work_queue: queue.Queue,
        state_cb: Callable[[str], None],
    ) -> None:
        self.cfg = cfg
        self.work_queue = work_queue
        self.state_cb = state_cb
        self._chunks: list[np.ndarray] = []
        self._recording = False
        self._lock = threading.Lock()
        self._stream: sd.InputStream | None = None
        self._max_samples = cfg.audio.samplerate * cfg.audio.max_duration_seconds
        self._sample_count = 0

    def _callback(
        self,
        indata: np.ndarray,
        frames: int,
        time: Any,
        status: sd.CallbackFlags,
    ) -> None:
        if status:
            log.warning("sounddevice status: %s", status)
        with self._lock:
            if not self._recording:
                return
            self._chunks.append(indata.copy())
            self._sample_count += frames
            if self._sample_count >= self._max_samples:
                log.warning("Max duration reached, auto-stopping")
                threading.Thread(target=self.stop_recording, daemon=True).start()

    def start(self) -> None:
        self._stream = sd.InputStream(
            samplerate=self.cfg.audio.samplerate,
            channels=self.cfg.audio.channels,
            dtype="float32",
            callback=self._callback,
        )
        self._stream.start()
        log.debug("Audio stream started")

    def start_recording(self) -> None:
        with self._lock:
            if self._recording:
                return
            self._chunks = []
            self._sample_count = 0
            self._recording = True
        self.state_cb("RECORDING")
        log.debug("Recording started")

    def stop_recording(self, use_agent: bool = False) -> None:
        with self._lock:
            if not self._recording:
                return
            self._recording = False
            chunks = self._chunks
            self._chunks = []

        if chunks:
            audio = np.concatenate(chunks, axis=0).flatten()
            self.work_queue.put((audio, use_agent))
            log.debug("Enqueued %.2fs of audio", len(audio) / self.cfg.audio.samplerate)
            self.state_cb("PROCESSING")
        else:
            self.state_cb("IDLE")

    def close(self) -> None:
        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None
