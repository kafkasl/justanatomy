from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from typing import Literal

import numpy as np
from PIL import Image

View = Literal["front", "back", "left", "right"]


@dataclass(frozen=True)
class RenderResult:
    png_bytes: bytes
    image: Image.Image


def pv_import():
    try:
        import pyvista as pv
    except Exception as e:
        raise ImportError(
            "Mesh rendering requires optional deps. Install with `uv sync --extra mesh` "
            "or `uv pip install -e \".[mesh]\"`."
        ) from e
    return pv


def configure_backend(pv) -> None:
    try: pv.set_jupyter_backend("panel")
    except Exception: pass


def apply_view(p, view: View) -> None:
    if view == "front": p.view_xz()
    elif view == "back": p.view_xz(); p.camera.azimuth += 180
    elif view == "left": p.view_yz()
    elif view == "right": p.view_yz(); p.camera.azimuth += 180
    else: raise ValueError(f"Unknown view: {view}")


def png_bytes(arr: np.ndarray) -> bytes:
    if arr.dtype != np.uint8: arr = arr.astype(np.uint8)
    if arr.ndim != 3 or arr.shape[-1] not in (3, 4): raise ValueError(f"Unexpected image shape: {arr.shape}")
    mode = "RGBA" if arr.shape[-1] == 4 else "RGB"
    img = Image.fromarray(arr, mode=mode)
    bio = BytesIO()
    img.save(bio, format="PNG")
    return bio.getvalue()


def as_render_result(arr: np.ndarray) -> RenderResult:
    b = png_bytes(arr)
    return RenderResult(png_bytes=b, image=Image.open(BytesIO(b)))

