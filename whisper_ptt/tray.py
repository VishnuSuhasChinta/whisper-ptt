import logging
import threading
from collections.abc import Callable

import pystray
from PIL import Image, ImageDraw

log = logging.getLogger(__name__)

_COLORS: dict[str, tuple[int, int, int]] = {
    "IDLE": (128, 128, 128),
    "RECORDING": (220, 50, 50),
    "PROCESSING": (220, 180, 0),
}


def _make_icon(color: tuple[int, int, int]) -> Image.Image:
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse([8, 8, 56, 56], fill=color)
    return img


class TrayIcon:
    def __init__(self, on_quit: Callable[[], None]) -> None:
        self._on_quit = on_quit
        self._icon = pystray.Icon(
            "wispr_ptt",
            _make_icon(_COLORS["IDLE"]),
            "Wispr PTT — IDLE",
            menu=pystray.Menu(
                pystray.MenuItem("Status: IDLE", None, enabled=False),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Quit", self._quit),
            ),
        )

    def set_state(self, state: str) -> None:
        self._icon.icon = _make_icon(_COLORS.get(state, _COLORS["IDLE"]))
        self._icon.title = f"Wispr PTT — {state}"

    def _quit(self, icon: pystray.Icon, item: pystray.MenuItem) -> None:
        self._on_quit()
        icon.stop()

    def run(self) -> None:
        self._icon.run()

    def run_detached(self) -> None:
        """Run pystray in a daemon thread so the main thread stays free for tkinter."""
        threading.Thread(target=self._icon.run, daemon=True, name="Tray").start()
