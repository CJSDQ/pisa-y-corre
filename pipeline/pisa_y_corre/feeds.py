import json

import pandas as pd

from . import http

FIELDS = ",".join([
    "allPlays", "about", "atBatIndex", "count", "outs", "runners", "movement", "originBase", "start",
    "end", "isOut", "outBase", "details", "runner", "id", "credits", "player", "position",
    "abbreviation", "credit", "playEvents", "playId", "isPitch",
])
OUTFIELD = {"LF", "CF", "RF"}
ERRORS = {"f_fielding_error", "f_throwing_error", "f_error_dropped_ball"}
BASE_ORDER = {"1B": 1, "2B": 2, "3B": 3}


def feed_url(pk) -> str:
    return f"https://statsapi.mlb.com/api/v1/game/{pk}/playByPlay?fields={FIELDS}"


def load_feed(pk) -> dict:
    text = http.cached_get("feeds", str(pk), feed_url(pk), "json")
    return json.loads(text) if text else {}


def find_play(feed: dict, at_bat_number: int):
    for p in feed.get("allPlays", []):
        if p.get("about", {}).get("atBatIndex") == at_bat_number - 1:
            return p
    return None


def last_play_id(play: dict):
    ids = [e.get("playId") for e in play.get("playEvents", []) if e.get("isPitch") and e.get("playId")]
    return ids[-1] if ids else None


def runner_rows(play: dict, rid: int):
    return [r for r in play.get("runners", []) if r.get("details", {}).get("runner", {}).get("id") == rid]


def label(play: dict, rid: int) -> str:
    rows = runner_rows(play, rid)
    credits = [c for r in play.get("runners", []) for c in r.get("credits", [])]
    if any(c.get("credit") in ERRORS for c in credits):
        return "error"
    if any(r.get("movement", {}).get("end") == "score" for r in rows):
        return "safe"
    outs = [r for r in rows if r.get("movement", {}).get("isOut")]
    if outs:
        mv = outs[-1]["movement"]
        if mv.get("outBase") == "4B":
            of_assist = any(c.get("credit") in ("f_assist_of", "f_assist")
                            and c.get("position", {}).get("abbreviation") in OUTFIELD
                            for c in outs[-1].get("credits", []))
            return "out" if of_assist else "out_other"
        return "out_elsewhere"
    return "held"


def end_state(play: dict, start: dict):
    where = {rid: base for base, rid in start.items() if rid}
    runs = 0
    for r in play.get("runners", []):
        rid = r.get("details", {}).get("runner", {}).get("id")
        mv = r.get("movement", {})
        if mv.get("end") == "score":
            runs += 1
            where.pop(rid, None)
        elif mv.get("isOut"):
            where.pop(rid, None)
        elif mv.get("end") in BASE_ORDER:
            where[rid] = mv["end"]
    outs = play.get("count", {}).get("outs")
    occupied = set(where.values())
    state = "".join("1" if b in occupied else "0" for b in ("1B", "2B", "3B"))
    return runs, outs, state


def label_all(cands: pd.DataFrame) -> pd.DataFrame:
    feeds = dict(zip(cands["game_pk"].unique(),
                     http.parallel(load_feed, list(cands["game_pk"].unique()))))
    rows = []
    for _, c in cands.iterrows():
        play = find_play(feeds.get(c["game_pk"], {}), int(c["at_bat_number"]))
        if play is None:
            rows.append({"lab": "no_feed", "play_id": None, "end_runs": None, "end_outs": None, "end_state": None})
            continue
        start = {"1B": _id(c["on_1b"]), "2B": _id(c["on_2b"]), "3B": _id(c["on_3b"])}
        runs, outs, state = end_state(play, start)
        rows.append({"lab": label(play, int(c["runner_id"])), "play_id": last_play_id(play),
                     "end_runs": runs, "end_outs": outs, "end_state": state})
    return pd.concat([cands.reset_index(drop=True), pd.DataFrame(rows)], axis=1)


def _id(v):
    return int(v) if pd.notna(v) else None
