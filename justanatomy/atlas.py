from pathlib import Path
from typing import Optional, Dict, Any, List, Literal

from .config import default_cache_dir
from .datasets.bodyparts3d import ensure_bodyparts3d
from .index import ensure_index, load_index, search_index
from .render._pyvista import pv_import, configure_backend, apply_view, as_render_result


class Atlas:
    """Local anatomy atlas backed by a cached BodyParts3D-derived dataset.

    On construction, we ensure the dataset is present under the XDG cache
    directory and an `index.json` exists for fast lookup.

    The main interface is `show(..., mode=...)`, which returns either an
    interactive view (when supported) or PNG bytes for tool use.
    """
    def __init__(self, dataset: str = "bodyparts3d", cache_dir: Optional[str] = None):
        self.dataset = dataset
        self.cache_dir = Path(cache_dir or default_cache_dir()).expanduser()
        self.dataset_dir = self.cache_dir / dataset
        self.index_path = self.dataset_dir / "index" / "index.json"
        self._ensure_ready(verbose=True)

    def _is_downloaded(self) -> bool:
        ext = self.dataset_dir / "extracted"
        try: return ext.exists() and any(ext.iterdir())
        except Exception: return False

    def _is_indexed(self) -> bool:
        return self.index_path.exists()

    def _ensure_ready(self, *, verbose: bool = False) -> None:
        if self.dataset != "bodyparts3d":
            raise ValueError(f"Unsupported dataset: {self.dataset}")
        if not self._is_downloaded():
            if verbose:
                print(f"[justanatomy] downloading dataset → {self.dataset_dir}")
            ensure_bodyparts3d(self.dataset_dir)
        if not self._is_indexed():
            if verbose:
                print(f"[justanatomy] building index → {self.index_path}")
            ensure_index(self.dataset_dir)

    def ensure_downloaded(self, url: Optional[str] = None) -> None:
        """Ensure the dataset exists on disk (advanced).

        Most users should not call this; `Atlas()` ensures readiness.
        """
        if self.dataset != "bodyparts3d":
            raise ValueError(f"Unsupported dataset: {self.dataset}")
        ensure_bodyparts3d(self.dataset_dir, url=url)

    def ensure_index(self) -> None:
        """Ensure `index.json` exists (advanced).

        Most users should not call this; `Atlas()` ensures readiness.
        """
        ensure_index(self.dataset_dir)

    def parts(self) -> List[str]:
        """Return all part IDs (e.g. `FMA79980`)."""
        idx = load_index(self.index_path)
        return sorted(idx["parts"].keys())

    def get(self, part_id: str) -> Dict[str, Any]:
        """Return metadata for a part ID."""
        idx = load_index(self.index_path)
        part = idx["parts"].get(part_id)
        if part is None:
            raise KeyError(f"Unknown part_id: {part_id}. Try atlas.search(...) or atlas.parts().")
        return part

    def search(self, query: str, k: int = 10) -> List[str]:
        """Search the index and return up to `k` matching part IDs."""
        idx = load_index(self.index_path)
        return search_index(idx, query, k=k)

    def show(
        self,
        part_id: str,
        *,
        mode: Literal["auto", "interactive", "image"] = "auto",
        skin_id: str = "FMA7163",
        view: Literal["front", "back", "left", "right"] = "front",
        size: tuple[int, int] = (900, 1200),
        skin_opacity: float = 0.12,
        skin_color: str = "#E7E7E7",
        part_opacity: float = 1.0,
        part_color: str = "#E07A1F",
        bg: str = "white",
        zoom: float = 1.25,
        notebook: bool = True,
    ):
        """Render a full-body view with one highlighted part.

        - `mode="interactive"`: return an interactive viewer (when supported).
        - `mode="image"`: return PNG bytes (and a PIL image wrapper).
        - `mode="auto"`: try interactive, fall back to image.
        """
        pv = pv_import()

        skin = self.get(skin_id)
        part = self.get(part_id)

        skin_path = self.dataset_dir / skin["mesh_path"]
        part_path = self.dataset_dir / part["mesh_path"]

        def _render(m: Literal["interactive", "image"]):
            skin_mesh = pv.read(str(skin_path))
            part_mesh = pv.read(str(part_path))

            if m == "interactive":
                configure_backend(pv)
                p = pv.Plotter(notebook=notebook)
            else:
                p = pv.Plotter(off_screen=True, window_size=size)

            p.set_background(bg)
            try: p.enable_anti_aliasing("ssaa")
            except Exception: pass

            p.add_mesh(
                skin_mesh,
                color=skin_color,
                opacity=skin_opacity,
                smooth_shading=True,
                specular=0.1,
                specular_power=10.0,
            )
            p.add_mesh(
                part_mesh,
                color=part_color,
                opacity=part_opacity,
                smooth_shading=True,
                specular=0.25,
                specular_power=20.0,
            )

            p.reset_camera()
            apply_view(p, view)
            if zoom: p.camera.zoom(zoom)

            if m == "interactive": return p.show()
            img = p.screenshot(return_img=True)
            p.close()
            return as_render_result(img)

        if mode == "image": return _render("image")
        if mode == "interactive": return _render("interactive")
        try: return _render("interactive")
        except Exception: return _render("image")
