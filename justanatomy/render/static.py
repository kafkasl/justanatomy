from __future__ import annotations
from pathlib import Path
from PIL import Image
from io import BytesIO
from IPython.display import display, Image as IPyImage

def show_png(path: Path, size: int = 512):
    img = Image.open(path)
    img.thumbnail((size, size))
    bio = BytesIO()
    img.save(bio, format="PNG")
    display(IPyImage(data=bio.getvalue()))
    return img
