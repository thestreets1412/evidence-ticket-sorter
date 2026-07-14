from tkinter import Label, Toplevel

from tkinter import ttk

from . import palette
from .icon import load_window_icon


class InfoDialog(Toplevel):
    def __init__(self, parent, title="", message="", width=360, height=180):
        super().__init__(parent)
        self.parent = parent

        self.overrideredirect(True)
        self.resizable(False, False)
        self.configure(bg=palette.SURFACE_ALT)

        icon_path = getattr(parent.winfo_toplevel(), "icon_path", "")
        self._icon_photo = load_window_icon(self, icon_path, default=False)

        self.update_idletasks()
        px, py = parent.winfo_rootx(), parent.winfo_rooty()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        x = px + (pw - width) // 2
        y = py + (ph - height) // 2
        self.geometry(f"{width}x{height}+{x}+{y}")

        inner = Label(self, bg=palette.BG, bd=0)
        inner.place(x=2, y=2, relwidth=1.0, width=-4, relheight=1.0, height=-4)

        ttk.Label(inner, text=title, style="Header.TLabel", anchor="center").place(
            x=0, y=18, relwidth=1.0, height=28
        )
        ttk.Label(
            inner,
            text=message,
            style="TLabel",
            anchor="center",
            justify="center",
            wraplength=width - 60,
        ).place(x=20, y=56, relwidth=1.0, width=-40, height=60)

        ok_button = ttk.Button(inner, text="OK", style="Accent.TButton", command=self._on_ok)
        ok_button.place(relx=0.5, x=-60, rely=1.0, y=-56, width=120, height=40)

        self.transient(parent)
        self.grab_set()
        self.focus_set()
        self.bind("<Return>", lambda e: self._on_ok())

    def _on_ok(self):
        self.grab_release()
        self.destroy()
        self.parent.lift()
        self.parent.focus_force()
