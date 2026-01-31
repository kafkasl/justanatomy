from justanatomy.index import build_index
from justanatomy.config import default_cache_dir

if __name__=='__main__':
    ds = default_cache_dir()/'bodyparts3d'
    out = ds/'index'/'index.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    build_index(ds, out)
    print('Wrote', out)
