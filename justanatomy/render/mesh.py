from __future__ import annotations
from pathlib import Path
import pyvista as pv

def _configure_backend():
    try:
        pv.set_jupyter_backend("panel")
    except Exception:
        pass

def show_mesh_file(path: Path, opacity: float = 1.0, notebook: bool = True):
    _configure_backend()
    mesh = pv.read(str(path))
    plotter = pv.Plotter(notebook=notebook)
    plotter.add_mesh(mesh, opacity=opacity)
    return plotter.show()
