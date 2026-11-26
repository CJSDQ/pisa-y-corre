import hashlib
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

from .config import CACHE, USER_AGENT, WORKERS

_session = requests.Session()
_session.headers["User-Agent"] = USER_AGENT


def get(url: str, timeout: int = 120, tries: int = 4) -> str:
    for attempt in range(tries):
        try:
            r = _session.get(url, timeout=timeout)
            if r.status_code == 200:
                return r.text
            if r.status_code in (404, 410):
                return ""
        except requests.RequestException:
            pass
        time.sleep(2 ** attempt)
    raise RuntimeError(f"No response after {tries} tries: {url}")


def cache_path(kind: str, key: str, ext: str) -> Path:
    safe = hashlib.sha1(key.encode()).hexdigest()[:16] if len(key) > 60 else key
    p = CACHE / kind / f"{safe}.{ext}"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def cached_get(kind: str, key: str, url: str, ext: str = "txt", use_cache: bool = True, timeout: int = 120) -> str:
    p = cache_path(kind, key, ext)
    if use_cache and p.exists():
        return p.read_text(encoding="utf-8")
    text = get(url, timeout=timeout)
    if use_cache:
        p.write_text(text, encoding="utf-8")
    return text


def parallel(fn, items, workers: int = WORKERS):
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(fn, items))
