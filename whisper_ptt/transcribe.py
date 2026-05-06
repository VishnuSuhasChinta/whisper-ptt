import logging

import numpy as np

from config import AppConfig

log = logging.getLogger(__name__)


class Transcriber:
    def __init__(self, cfg: AppConfig) -> None:
        self.cfg = cfg
        self.model = None

    def load(self) -> None:
        import torch
        from faster_whisper import WhisperModel

        device = self.cfg.model.device
        compute_type = self.cfg.model.compute_type

        if device == "cuda" and not torch.cuda.is_available():
            log.warning("CUDA not available — falling back to CPU/int8 (expect ~3s latency)")
            device = "cpu"
            compute_type = "int8"

        log.info(
            "Loading Whisper '%s' on %s (%s) — first run downloads ~500MB",
            self.cfg.model.size, device, compute_type,
        )
        self.model = WhisperModel(
            self.cfg.model.size,
            device=device,
            compute_type=compute_type,
        )
        log.info("Model ready")

    def transcribe(self, audio: np.ndarray) -> str:
        segments, _ = self.model.transcribe(
            audio,
            language=self.cfg.model.language,
            beam_size=5,
            vad_filter=True,
        )
        return " ".join(seg.text.strip() for seg in segments).strip()
