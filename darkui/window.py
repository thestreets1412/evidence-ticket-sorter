import os
from tkinter import Tk, Frame

from PIL import Image, ImageTk

from . import palette
from .style import apply_dark_style
from .titlebar import TitleBar
from .resize_grip import ResizeGrip


class FramelessWindow(Tk):
    def __init__(
        self,
        title="",
        width=580,
        height=600,
        icon_path="",
        titlebar_height=36,
        min_width=None,
        min_height=None,
    ):
        super().__init__()
        self.title(title)
        self.titlebar_height = titlebar_height
        self._icon_photo = None

        min_width = min_width or max(360, width // 2)
        min_height = min_height or max(400, (height + titlebar_height) // 2)

        self.geometry(f"{width}x{height + titlebar_height}")
        self.minsize(min_width, min_height)
        self.resizable(True, True)
        self.configure(bg=palette.BG)
        self.overrideredirect(True)
        self.bind("<Map>", self._on_map)
        self._set_icon(icon_path)

        apply_dark_style(self)

        self.titlebar = TitleBar(
            self,
            title=title,
            icon_path=icon_path,
            height=titlebar_height,
            on_minimize=self._minimize,
            on_close=self.destroy,
        )
        self.titlebar.place(x=0, y=0, relwidth=1.0, height=titlebar_height)

        self.content = Frame(self, bg=palette.BG)
        self.content.place(x=0, y=titlebar_height, relwidth=1.0, relheight=1.0, height=-titlebar_height)

        self.resize_grip = ResizeGrip(self, min_width=min_width, min_height=min_height)
        self.resize_grip.place(relx=1.0, rely=1.0, x=-16, y=-16, width=16, height=16)

    def _set_icon(self, icon_path):
        if icon_path and os.path.isfile(icon_path):
            self._icon_photo = ImageTk.PhotoImage(Image.open(icon_path))
            self.iconphoto(True, self._icon_photo)

    def _minimize(self):
        self.overrideredirect(False)
        self.iconify()

    def _on_map(self, event):
        if self.state() == "normal":
            self.after(10, lambda: self.overrideredirect(True))
