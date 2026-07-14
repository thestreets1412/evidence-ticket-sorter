import os

from PIL import Image, ImageTk


def load_window_icon(window, icon_path, default=False):
    if not icon_path or not os.path.isfile(icon_path):
        return None

    photo = ImageTk.PhotoImage(Image.open(icon_path))
    window.iconphoto(default, photo)
    return photo
