from __future__ import annotations
from pathlib import Path
from typing import Optional, Dict, Any, List

from .config import default_cache_dir
from .datasets.bodyparts3d import ensure_bodyparts3d
from .index import ensure_index, load_index, search_index
from .render.static import show_png

try:
    from .render.mesh import show_mesh_file
except Exception:
    show_mesh_file = None

class Atlas:
    def __init__(self, dataset: str = "bodyparts3d", cache_dir: Optional[str] = None):
        self.dataset = dataset
        self.cache_dir = Path(cache_dir or default_cache_dir()).expanduser()
        self.dataset_dir = self.cache_dir / dataset
        self.index_path = self.dataset_dir / "index" / "index.json"

    def ensure_downloaded(self, url: Optional[str] = None) -> None:
        if self.dataset != "bodyparts3d":
            raise ValueError(f"Unsupported dataset: {self.dataset}")
        ensure_bodyparts3d(self.dataset_dir, url=url)

    def ensure_index(self) -> None:
        ensure_index(self.dataset_dir)

    def parts(self) -> List[str]:
        idx = load_index(self.index_path)
        return sorted(idx["parts"].keys())

    def get(self, part_id: str) -> Dict[str, Any]:
        idx = load_index(self.index_path)
        part = idx["parts"].get(part_id)
        if part is None:
            raise KeyError(f"Unknown part_id: {part_id}. Try atlas.search(...) or atlas.parts().")
        return part

    def search(self, query: str, k: int = 10) -> List[str]:
        idx = load_index(self.index_path)
        return search_index(idx, query, k=k)

    def show_image(self, part_id: str, size: int = 512):
        part = self.get(part_id)
        img = part.get("image_path")
        if not img:
            raise FileNotFoundError(f"No image preview for {part_id}. Install mesh deps and use show_mesh().")
        return show_png(self.dataset_dir / img, size=size)

    def show_mesh(self, part_id: str, opacity: float = 1.0, notebook: bool = True):
        if show_mesh_file is None:
            raise ImportError("Mesh rendering requires optional deps: pip install -e '.[mesh]'")
        part = self.get(part_id)
        mesh = part.get("mesh_path")
        if not mesh:
            raise FileNotFoundError(f"No mesh for {part_id}.")
        return show_mesh_file(self.dataset_dir / mesh, opacity=opacity, notebook=notebook)
