import queue
import tkinter as tk

_SIZE = 64
_PAD = 4


class RecordingOverlay:
    """Floating mic indicator — visible only while RECORDING."""

    def __init__(self, state_queue: queue.Queue) -> None:
        self._queue = state_queue

        self._root = tk.Tk()
        self._root.overrideredirect(True)          # no title bar / border
        self._root.wm_attributes("-topmost", True)
        self._root.wm_attributes("-transparentcolor", "black")  # punch out bg
        self._root.configure(bg="black")

        # Bottom-centre of primary monitor
        sw = self._root.winfo_screenwidth()
        sh = self._root.winfo_screenheight()
        x = (sw - _SIZE) // 2
        y = sh - _SIZE - 72                        # 72 px above taskbar
        self._root.geometry(f"{_SIZE}x{_SIZE}+{x}+{y}")

        c = tk.Canvas(
            self._root, width=_SIZE, height=_SIZE,
            bg="black", highlightthickness=0,
        )
        c.pack()

        # Red circle
        c.create_oval(_PAD, _PAD, _SIZE - _PAD, _SIZE - _PAD,
                      fill="#E03232", outline="")
        # Mic glyph via Segoe UI Emoji (Windows); graceful fallback to plain text
        c.create_text(_SIZE // 2, _SIZE // 2, text="🎙",
                      font=("Segoe UI Emoji", 22), fill="white")

        self._root.withdraw()   # hidden at startup
        self._poll()

    def _poll(self) -> None:
        try:
            while True:
                state = self._queue.get_nowait()
                if state == "RECORDING":
                    self._root.deiconify()
                    self._root.lift()
                else:
                    self._root.withdraw()
        except queue.Empty:
            pass
        self._root.after(100, self._poll)

    def stop(self) -> None:
        self._root.quit()

    def run(self) -> None:
        self._root.mainloop()
