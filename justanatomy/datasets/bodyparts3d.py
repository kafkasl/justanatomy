from __future__ import annotations
import os, zipfile, shutil
from pathlib import Path
from typing import Optional
import requests
from tqdm import tqdm

DEFAULT_ARCHIVE_URL = os.environ.get(
    "JUSTANATOMY_BP3D_URL",
    "https://github.com/tiagocharters/BodyParts3D/archive/refs/heads/main.zip",
)

def ensure_bodyparts3d(dataset_dir: Path, url: Optional[str] = None) -> None:
    dataset_dir.mkdir(parents=True, exist_ok=True)
    raw_dir = dataset_dir / "raw"
    ext_dir = dataset_dir / "extracted"
    raw_dir.mkdir(exist_ok=True)
    ext_dir.mkdir(exist_ok=True)

    if any(ext_dir.iterdir()):
        return

    u = url or DEFAULT_ARCHIVE_URL
    archive_path = raw_dir / "bodyparts3d.zip"
    _download(u, archive_path)
    _extract_and_normalize(archive_path, ext_dir)

def _download(url: str, dest: Path) -> None:
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        total = int(r.headers.get("content-length", 0))
        with open(dest, "wb") as f, tqdm(total=total, unit="B", unit_scale=True, desc=f"Downloading {dest.name}") as p:
            for chunk in r.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    f.write(chunk)
                    p.update(len(chunk))

def _extract_and_normalize(zip_path: Path, out_dir: Path) -> None:
    tmp = out_dir.parent / (out_dir.name + "_tmp")
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(zip_path, "r") as z:
        z.extractall(tmp)

    top_levels = [p for p in tmp.iterdir() if p.is_dir()]
    src_root = top_levels[0] if len(top_levels) == 1 else tmp

    for item in src_root.iterdir():
        target = out_dir / item.name
        if target.exists():
            if target.is_dir(): shutil.rmtree(target)
            else: target.unlink()
        shutil.move(str(item), str(target))

    shutil.rmtree(tmp)
