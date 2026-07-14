from tkinter import Label, Toplevel

from . import palette
from .icon import load_window_icon


class Tooltip:
    def __init__(self, widget, text, delay=400):
        self.widget = widget
        self.text = text
        self.delay = delay
        self._after_id = None
        self._tip = None
        self._tip_icon_photo = None

        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def _schedule(self, _event=None):
        self._cancel()
        self._after_id = self.widget.after(self.delay, self._show)

    def _cancel(self):
        if self._after_id is not None:
            self.widget.after_cancel(self._after_id)
            self._after_id = None

    def _show(self):
        if self._tip is not None or not self.widget.winfo_viewable():
            return

        x = self.widget.winfo_rootx()
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6

        self._tip = Toplevel(self.widget)
        self._tip.overrideredirect(True)
        self._tip.attributes("-topmost", True)
        self._tip.configure(bg=palette.SURFACE_ALT)

        icon_path = getattr(self.widget.winfo_toplevel(), "icon_path", "")
        self._tip_icon_photo = load_window_icon(self._tip, icon_path, default=False)

        Label(
            self._tip,
            text=self.text,
            bg=palette.SURFACE_ALT,
            fg=palette.FG,
            font=("Segoe UI", 9),
            justify="left",
            padx=8,
            pady=6,
        ).pack()

        self._tip.update_idletasks()
        self._tip.geometry(f"+{x}+{y}")

    def _hide(self, _event=None):
        self._cancel()
        if self._tip is not None:
            self._tip.destroy()
            self._tip = None
            self._tip_icon_photo = None
