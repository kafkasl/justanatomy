from __future__ import annotations
import csv, json
from pathlib import Path
from typing import Dict, Any, List, Tuple
from .utils.text import normalize, tokenize

def ensure_index(dataset_dir: Path) -> None:
    index_dir = dataset_dir / "index"
    index_dir.mkdir(exist_ok=True)
    index_path = index_dir / "index.json"
    if index_path.exists(): return
    build_index(dataset_dir, index_path)

def load_index(index_path: Path) -> Dict[str, Any]:
    if not index_path.exists():
        raise FileNotFoundError(f"Index not found at {index_path}. Run atlas.ensure_index().")
    return json.loads(index_path.read_text(encoding="utf-8"))

def build_index(dataset_dir: Path, out_path: Path) -> None:
    ext = dataset_dir / "extracted"
    csv_path = ext / "FMA_ID_label_obj.csv"
    stl_dir = ext / "stl"
    png_dir = ext / "png"

    if not csv_path.exists(): raise FileNotFoundError(f"Missing mapping file: {csv_path}")
    if not stl_dir.exists(): raise FileNotFoundError(f"Missing stl directory: {stl_dir}")

    stl_by_name = {p.name: p for p in stl_dir.glob("*.stl")}
    png_by_name = {p.name: p for p in png_dir.glob("*.png")} if png_dir.exists() else {}

    parts: Dict[str, Any] = {}
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            fmaid = (row.get("FMAID") or row.get("fmaid") or "").strip()
            pref = (row.get("preferredName") or row.get("preferredname") or "").strip()
            if not fmaid or not pref: continue
            part_id = f"FMA{fmaid}"
            stl_name = f"{part_id}.stl"
            stl_path = stl_by_name.get(stl_name)
            if stl_path is None: continue
            png_path = png_by_name.get(f"{part_id}.png")

            parts[part_id] = {
                "name": pref,
                "ids": {"fma": fmaid},
                "mesh_path": str(stl_path.relative_to(dataset_dir)),
                "image_path": str(png_path.relative_to(dataset_dir)) if png_path else None,
                "synonyms": _basic_synonyms(pref),
            }

    idx = {
        "dataset": "bodyparts3d",
        "version": "0.1.0",
        "source": "https://github.com/tiagocharters/BodyParts3D",
        "parts": parts,
    }
    out_path.write_text(json.dumps(idx, indent=2), encoding="utf-8")

def _basic_synonyms(name: str) -> List[str]:
    n = normalize(name)
    syns = {n}
    if n.startswith("left "): syns.add(n.replace("left ", "", 1) + " left")
    if n.startswith("right "): syns.add(n.replace("right ", "", 1) + " right")
    return sorted(syns)

def search_index(index: Dict[str, Any], query: str, k: int = 10) -> List[str]:
    qn = normalize(query)
    qt = tokenize(qn)
    scored: List[Tuple[float, str]] = []

    for pid, meta in index["parts"].items():
        score = 0.0
        if normalize(pid) == qn: score += 100.0
        name = normalize(meta.get("name",""))
        syns = [normalize(s) for s in (meta.get("synonyms") or [])]

        if name == qn: score += 60.0
        if qn and qn in name: score += 30.0
        for s in syns:
            if s == qn: score += 50.0
            elif qn and qn in s: score += 20.0

        tokens = set(tokenize(name))
        for s in syns: tokens |= set(tokenize(s))
        if qt:
            score += 10.0 * (len(tokens & set(qt)) / max(1, len(set(qt))))
        if score > 0: scored.append((score, pid))

    scored.sort(reverse=True, key=lambda x: x[0])
    return [pid for _, pid in scored[:k]]
