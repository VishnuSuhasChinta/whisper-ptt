# Push-to-Talk Transcription — PRD v1

## Overview

A background daemon that records microphone audio on hotkey hold, transcribes with Whisper (CUDA), and injects text at the active cursor. No UI. Local only. Zero cloud calls.

---

## Functional Requirements

| # | Requirement |
|---|---|
| F1 | Hold hotkey → mic recording starts |
| F2 | Release hotkey → recording stops, transcription begins |
| F3 | Max recording duration: 60s (auto-stop with audible beep) |
| F4 | Transcribed text injected at active cursor position |
| F5 | Injection via clipboard-swap (primary), `keyboard.write` (fallback) |
| F6 | Tray icon with status indicator (IDLE / RECORDING / PROCESSING) |
| F7 | Graceful exit via tray menu |
| F8 | All config in `config.yaml` — no hardcoded values |
| F9 | Audio never written to disk — in-memory buffer only |
| F10 | Windows startup entry (Task Scheduler) — optional, opt-in via config |

---

## Non-Functional Requirements

| # | Requirement |
|---|---|
| N1 | Record-to-text latency: ≤ 0.5s (6s utterance, small model, CUDA) |
| N2 | No internet required after initial model download |
| N3 | No audio data persists after injection |
| N4 | Hotkey listener must not block during transcription |

---

## Architecture

```
[Global Hotkey Thread]
        │ enqueue(raw_audio_buffer)
        ▼
[Audio Capture Thread]  ← sounddevice InputStream, 16kHz mono float32
        │ on release: flush buffer to queue
        ▼
[Work Queue]  ← thread-safe queue.Queue
        │
        ▼
[Worker Thread]
    ├── resample (if needed)
    ├── faster-whisper inference (CUDA)
    └── inject text
        ├── primary: save clipboard → write → Ctrl+V → restore clipboard
        └── fallback: keyboard.write()
        │
        ▼
[Tray Icon Thread]  ← pystray (independent, always responsive)
```

**State machine (Worker Thread):**

```
IDLE ──hotkey_down──► RECORDING ──hotkey_up──► TRANSCRIBING ──done──► IDLE
                          │                          │
                     60s timeout                 rapid press
                          │                    (enqueue, wait)
                       auto-stop
```

Rapid press while TRANSCRIBING: new audio is enqueued. Worker processes sequentially — never drops, never races.

---

## Tech Stack

### Core
- Python 3.10+
- `queue.Queue` for thread-safe producer-consumer

### Audio
- `sounddevice` — InputStream, `samplerate=16000`, `channels=1`, `dtype='float32'`
- No resampling needed (capture native 16kHz)
- Buffer: accumulate numpy chunks in a list, `np.concatenate` on stop

### Whisper
- `faster-whisper` (CTranslate2 backend)
- `device="cuda"`, `compute_type="float16"`
- `model_size_or_path="small"` (default) — configurable
- `language="en"` hardcoded (configurable)
- Pre-download model on first run with progress output

### Hotkey
- `keyboard` library (Windows primary)
- `keyboard.on_press_key` / `keyboard.on_release_key`
- Note: requires non-elevated process. If target window is elevated, falls back to clipboard-only injection with warning log

### Text Injection
- Primary: `pyperclip` clipboard-swap + `pyautogui.hotkey('ctrl', 'v')`
  - Save original clipboard → set text → paste → restore original
  - 50ms delay between set and paste (app processing time)
- Fallback: `keyboard.write(text, delay=0.01)`
- Injection method selectable in `config.yaml`

### Tray
- `pystray` + `Pillow` for icon rendering
- Three icon states: gray (IDLE), red (RECORDING), yellow (PROCESSING)
- Menu: `Status`, `---`, `Quit`

### Config
- `pyyaml` — `config.yaml` in script directory

---

## Configuration (`config.yaml`)

```yaml
hotkey: "ctrl+shift+space"      # avoid: ctrl+space (IME), F5 (browser refresh)

model:
  size: "small"                  # tiny | base | small | medium
  device: "cuda"                 # cuda | cpu
  compute_type: "float16"        # float16 (cuda) | int8 (cpu fallback)
  language: "en"                 # ISO 639-1 or "auto" (unreliable, avoid)

audio:
  samplerate: 16000
  channels: 1
  max_duration_seconds: 60

injection:
  method: "clipboard"            # clipboard | keyboard_write
  clipboard_restore_delay_ms: 50

startup:
  add_to_windows_startup: false  # true = add Task Scheduler entry on first run

log_level: "INFO"                # DEBUG | INFO | WARNING
```

---

## Latency Budget

| Step | Target |
|---|---|
| Hotkey → first audio sample | < 30ms |
| Audio capture overhead | ~0ms (streaming) |
| `np.concatenate` on stop | < 5ms |
| Whisper `small` + CUDA (6s audio) | ~300–400ms |
| Clipboard-swap inject | < 100ms |
| **Total (6s utterance)** | **~450ms** |

CPU fallback (`int8`, `small`): ~2.5–3s for same utterance. Acceptable only for short clips.

---

## First-Run Behavior

On first launch:
1. Check if model exists in HuggingFace cache
2. If not: print download size estimate (`small` ≈ 500MB), download with progress bar
3. Check CUDA availability (`torch.cuda.is_available()`). If false: warn, fall back to `device="cpu"`, `compute_type="int8"`, update latency expectation in log
4. Register hotkey, start all threads, show tray icon

---

## Threading Model

| Thread | Responsibility | Blocks on |
|---|---|---|
| Main | Init, model load, thread spawn | Nothing (exits after spawn) |
| Hotkey | Detect press/release, signal Audio thread | Nothing |
| Audio Capture | InputStream callback, buffer accumulate | Nothing |
| Worker | Dequeue audio, transcribe, inject | `queue.get()` (blocks until audio ready) |
| Tray | Icon + menu event loop | pystray internal loop |

Hotkey thread never calls Whisper. Worker thread never listens to hotkeys. No shared mutable state except the queue.

---

## Audio Handling Policy

- Audio captured into a `list` of `np.ndarray` chunks in the Audio thread
- On hotkey release: chunks moved to queue as a single `np.ndarray` (`np.concatenate`)
- Reference in Audio thread cleared immediately after enqueue
- Worker processes and discards audio array after injection
- No temp files. No logging of audio content.

---

## Known Limitations

| Limitation | Impact | Mitigation |
|---|---|---|
| `keyboard` lib fails on elevated target windows | Hotkey detected, paste may fail | Log warning; clipboard method still injects via Ctrl+V |
| macOS unsupported | N/A for current target (Windows) | `pynput` path documented for future |
| Clipboard-swap clobbers clipboard during inject | ~150ms window | Restore after paste; acceptable for MVP |
| Model auto-detect (`language="auto"`) inaccurate | Wrong language transcription | Default `"en"`, document in config |
| First-run model download (~500MB) | Surprise bandwidth use | Print warning + size before downloading |

---

## Out of Scope (v0)

- Streaming / incremental paste
- macOS / Linux support
- App-specific behavior profiles
- Auto punctuation / rewrite agent
- GUI settings panel
- Multiple simultaneous hotkeys

---

## File Structure

```
whisper_ptt/
├── main.py          # entry point, thread orchestration
├── config.py        # load + validate config.yaml
├── audio.py         # sounddevice capture, buffer management
├── transcribe.py    # faster-whisper wrapper, model init
├── inject.py        # clipboard-swap + keyboard.write injection
├── tray.py          # pystray icon + state management
├── config.yaml      # user config (gitignored if personal)
└── requirements.txt
```

---

## Dependencies (`requirements.txt`)

```
faster-whisper
sounddevice
numpy
keyboard
pystray
Pillow
pyperclip
pyautogui
pyyaml
torch  # for cuda availability check
```

Install order matters: install `torch` with CUDA index before `faster-whisper`.

```bash
pip install torch --index-url https://download.pytorch.org/whl/cu121
pip install faster-whisper sounddevice numpy keyboard pystray Pillow pyperclip pyautogui pyyaml
```