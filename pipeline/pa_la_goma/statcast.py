import io
from datetime import date, timedelta

import numpy as np
import pandas as pd

from . import http
from .config import (AIR_BALLS, CHUNK_DAYS, GAME_TYPES, MIN_DEPTH_FT, OF_LOCATIONS,
                     RECENT_DAYS_UNCACHED, SAVANT_ROW_CAP, SEASON_WINDOW, SEASONS, TAG_EVENTS)

COLUMNS = [
    "game_pk", "game_date", "game_type", "at_bat_number", "pitch_number", "events", "des",
    "bb_type", "hit_location", "hc_x", "hc_y", "launch_speed", "launch_angle", "hit_distance_sc",
    "on_1b", "on_2b", "on_3b", "outs_when_up", "inning", "inning_topbot", "home_team", "away_team",
    "bat_score", "fld_score", "post_bat_score", "batter", "fielder_7", "fielder_8", "fielder_9",
    "of_fielding_alignment",
]


def search_url(start: date, end: date) -> str:
    gt = "".join(f"{g}%7C" for g in GAME_TYPES)
    return ("https://baseballsavant.mlb.com/statcast_search/csv?all=true&type=details"
            f"&player_type=batter&hfGT={gt}&game_date_gt={start}&game_date_lt={end}")


def fetch_range(start: date, end: date) -> pd.DataFrame:
    fresh = (date.today() - end).days <= RECENT_DAYS_UNCACHED
    text = http.cached_get("savant", f"{start}_{end}", search_url(start, end), "csv",
                           use_cache=not fresh, timeout=400)
    if not text.strip():
        return pd.DataFrame(columns=COLUMNS)
    df = pd.read_csv(io.StringIO(text), low_memory=False)
    if len(df) >= SAVANT_ROW_CAP and start < end:
        mid = start + (end - start) // 2
        return pd.concat([fetch_range(start, mid), fetch_range(mid + timedelta(days=1), end)])
    return df[[c for c in COLUMNS if c in df.columns]]


def chunks():
    today = date.today()
    for yr in SEASONS:
        s = date.fromisoformat(f"{yr}-{SEASON_WINDOW[0]}")
        e = min(date.fromisoformat(f"{yr}-{SEASON_WINDOW[1]}"), today)
        while s <= e:
            yield s, min(s + timedelta(days=CHUNK_DAYS - 1), e)
            s += timedelta(days=CHUNK_DAYS)


def plate_appearances() -> pd.DataFrame:
    parts = http.parallel(lambda c: fetch_range(*c), list(chunks()), workers=3)
    df = pd.concat([p for p in parts if len(p)], ignore_index=True)
    df = df[df["events"].notna() & (df["events"] != "")]
    return df.drop_duplicates(["game_pk", "at_bat_number"]).reset_index(drop=True)


def base_state(on1, on2, on3) -> pd.Series:
    b = lambda s: np.where(pd.notna(s), "1", "0")
    return pd.Series(np.char.add(np.char.add(b(on1), b(on2)), b(on3)), index=on1.index)


def re24(pa: pd.DataFrame) -> pd.DataFrame:
    d = pa[pa["game_type"] == "R"].copy()
    d = d[~((d["inning"] >= 9) & (d["inning_topbot"] == "Bot"))]
    key = ["game_pk", "inning", "inning_topbot"]
    d["inning_end"] = d.groupby(key)["post_bat_score"].transform("max")
    d["runs_roi"] = d["inning_end"] - d["bat_score"]
    d["state"] = base_state(d["on_1b"], d["on_2b"], d["on_3b"])
    return (d.groupby(["state", "outs_when_up"])["runs_roi"].mean()
            .rename("re").reset_index().rename(columns={"outs_when_up": "outs"}))


def candidates(pa: pd.DataFrame) -> pd.DataFrame:
    d = pa[pa["events"].isin(TAG_EVENTS)
           & pa["on_3b"].notna()
           & (pa["outs_when_up"] < 2)
           & pa["hit_location"].isin(list(OF_LOCATIONS))
           & pa["bb_type"].isin(AIR_BALLS)
           & pa["hc_x"].notna() & pa["hc_y"].notna()].copy()
    bad = d["des"].fillna("").str.lower().str.contains("error|interference|obstruction")
    d = d[~bad]
    d["x_ft"] = (d["hc_x"] - 125.42) * 2.5
    d["y_ft"] = (198.27 - d["hc_y"]) * 2.5
    d = d[d["y_ft"] > MIN_DEPTH_FT]
    loc = d["hit_location"].astype(int)
    d["pos"] = loc.map(OF_LOCATIONS)
    d["fielder_id"] = [row[f"fielder_{l}"] for l, (_, row) in zip(loc, d.iterrows())]
    d["runner_id"] = d["on_3b"].astype("int64")
    d["season"] = pd.to_datetime(d["game_date"]).dt.year
    return d.reset_index(drop=True)
