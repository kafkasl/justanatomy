from __future__ import annotations
import re, unicodedata

_STOP = {"the","a","an","of","to","and","muscle","bone","ligament","tendon"}

def normalize(s: str) -> str:
    s = s.strip().lower()
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r"[^a-z0-9\s_-]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

def tokenize(s: str):
    s = normalize(s)
    return [t for t in re.split(r"[\s_-]+", s) if t and t not in _STOP]
