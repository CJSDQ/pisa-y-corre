import html
import re

from . import http

VIDEO_PAGE = "https://baseballsavant.mlb.com/sporty-videos?playId={}"
CLIP_RE = re.compile(r"https://sporty-clips\.mlb\.com/[^\"'\s<>]+\.mp4")


def clip_url(play_id):
    if not play_id:
        return None
    page = http.cached_get("clips", play_id, VIDEO_PAGE.format(play_id), "html")
    m = CLIP_RE.search(page)
    return html.unescape(m.group(0)) if m else None


def lookup(play_ids):
    return dict(zip(play_ids, http.parallel(clip_url, list(play_ids))))
