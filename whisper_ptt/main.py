import logging
import queue
import subprocess
import sys
import threading
from pathlib import Path

import keyboard as kb

from agent import AgentProcessor
from audio import AudioCapture
from config import load_config
from inject import inject_text
from overlay import RecordingOverlay
from transcribe import Transcriber
from tray import TrayIcon


def main() -> None:
    cfg = load_config()
    logging.basicConfig(
        level=getattr(logging, cfg.log_level, logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    log = logging.getLogger("main")

    work_queue: queue.Queue = queue.Queue()
    overlay_queue: queue.Queue = queue.Queue()
    stop_event = threading.Event()
    tray_ref: list[TrayIcon] = []

    def set_state(state: str) -> None:
        log.info("State → %s", state)
        overlay_queue.put(state)
        if tray_ref:
            tray_ref[0].set_state(state)

    # Load model (blocking — shows progress on first run)
    transcriber = Transcriber(cfg)
    transcriber.load()

    agent_proc = AgentProcessor(cfg)

    # Start audio stream (always open; only buffers when recording)
    audio = AudioCapture(cfg, work_queue, set_state)
    audio.start()

    # Hotkeys: toggle recording; use_agent flag distinguishes raw vs agent path
    def _toggle_recording(use_agent: bool = False) -> None:
        if audio._recording:
            audio.stop_recording(use_agent=use_agent)
        else:
            audio.start_recording()

    kb.add_hotkey(cfg.hotkey, lambda: _toggle_recording(use_agent=False), suppress=False)
    kb.add_hotkey(cfg.agent.agent_hotkey, lambda: _toggle_recording(use_agent=True), suppress=False)

    # Worker: dequeue audio → transcribe → (optionally) agent → inject
    def worker() -> None:
        while not stop_event.is_set():
            try:
                audio_data, use_agent = work_queue.get(timeout=0.5)
            except queue.Empty:
                continue
            try:
                text = transcriber.transcribe(audio_data)
                log.info("Transcribed: %r", text)
                if text and use_agent and cfg.agent.enabled:
                    text = agent_proc.process(text)
                    log.info("Agent output: %r", text)
                if text:
                    inject_text(text, cfg)
            except Exception as exc:
                log.error("Worker error: %s", exc)
            finally:
                set_state("IDLE")

    threading.Thread(target=worker, daemon=True, name="Worker").start()

    if cfg.startup.add_to_windows_startup:
        _register_startup(log)

    overlay = RecordingOverlay(overlay_queue)

    def on_quit() -> None:
        log.info("Quitting")
        stop_event.set()
        audio.close()
        kb.unhook_all()
        overlay.stop()

    tray = TrayIcon(on_quit)
    tray_ref.append(tray)
    tray.run_detached()  # pystray in daemon thread; main thread runs tkinter

    log.info("Wispr PTT ready — raw: %s | agent: %s", cfg.hotkey, cfg.agent.agent_hotkey)
    overlay.run()  # blocks on tkinter mainloop


def _register_startup(log: logging.Logger) -> None:
    script = Path(__file__).resolve()
    cmd = (
        f'schtasks /create /tn "WisprPTT" '
        f'/tr "{sys.executable} {script}" '
        f"/sc ONLOGON /rl LIMITED /f"
    )
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode == 0:
        log.info("Registered Windows startup task: WisprPTT")
    else:
        log.warning("Startup registration failed: %s", result.stderr.strip())


if __name__ == "__main__":
    main()
