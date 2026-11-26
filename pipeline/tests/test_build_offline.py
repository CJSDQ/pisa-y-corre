import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import run
from pisa_y_corre import config, http, write


def fake_world(n_games=40, seed=3):
    rng = np.random.default_rng(seed)
    pas, feeds = [], {}
    for g in range(n_games):
        pk = 700000 + g
        plays = []
        for ab in range(1, 31):
            third = rng.random() < 0.4
            outs = int(rng.integers(0, 3))
            fly = third and outs < 2 and rng.random() < 0.7
            lab = rng.choice(["safe", "out", "held"], p=[0.6, 0.15, 0.25]) if fly else None
            row = dict(game_pk=pk, game_date="2025-06-01", game_type="R", at_bat_number=ab, pitch_number=3,
                       events="sac_fly" if lab == "safe" else ("field_out" if fly else "single"),
                       des="Fly ball", bb_type="fly_ball" if fly else "ground_ball",
                       hit_location=int(rng.choice([7, 8, 9])) if fly else 6,
                       hc_x=125.42 + rng.uniform(-60, 60), hc_y=198.27 - rng.uniform(90, 130),
                       launch_speed=95.0, launch_angle=32.0, hit_distance_sc=300,
                       on_1b=np.nan, on_2b=np.nan, on_3b=5000 + ab if third else np.nan,
                       outs_when_up=outs, inning=1 + ab // 4, inning_topbot="Top" if ab % 2 else "Bot",
                       home_team="SD", away_team="LAD", bat_score=0, fld_score=0,
                       post_bat_score=1 if lab == "safe" else 0, batter=4000 + ab,
                       fielder_7=7001, fielder_8=7002, fielder_9=7003, of_fielding_alignment="Standard")
            pas.append(row)
            runners = [{"details": {"runner": {"id": 4000 + ab}}, "movement": {"end": None, "isOut": True, "outBase": "1B"}, "credits": []}]
            if lab == "safe":
                runners.append({"details": {"runner": {"id": 5000 + ab}}, "movement": {"end": "score"}, "credits": []})
            if lab == "out":
                runners.append({"details": {"runner": {"id": 5000 + ab}},
                                "movement": {"end": None, "isOut": True, "outBase": "4B"},
                                "credits": [{"credit": "f_assist_of", "position": {"abbreviation": "CF"}}]})
            plays.append({"about": {"atBatIndex": ab - 1}, "count": {"outs": outs + (2 if lab == "out" else 1)},
                          "runners": runners, "playEvents": [{"isPitch": True, "playId": f"pid-{pk}-{ab}"}]})
        feeds[str(pk)] = json.dumps({"allPlays": plays})
    return pd.DataFrame(pas), feeds


def test_build_end_to_end(tmp_path, monkeypatch):
    pa, feeds = fake_world()
    ids = sorted(set(pa["on_3b"].dropna().astype(int)) | {7001, 7002, 7003} | set(pa["batter"]))
    sprint = pd.DataFrame({"player_id": ids, "sprint_speed": 27.0 + np.sin(ids), "competitive_runs": 50})
    arm = pd.DataFrame({"player_id": [7001, 7002, 7003], "arm_of": [85.0, 90.0, 95.0],
                        "arm_overall": [84.0, 89.0, 93.0], "total_throws_of": [80, 80, 80]})
    people = json.dumps({"people": [{"id": i, "fullName": f"Jugador {i}",
                                     "birthCountry": "Dominican Republic" if i % 3 == 0 else "USA"} for i in ids]})
    first_chunk = {"done": False}

    def fake(kind, key, url, ext="txt", use_cache=True, timeout=120):
        if kind == "savant":
            if first_chunk["done"]:
                return ""
            first_chunk["done"] = True
            return pa.to_csv(index=False)
        if kind == "feeds":
            return feeds[key]
        if kind == "sprint":
            return sprint.to_csv(index=False)
        if kind == "arm":
            return arm.to_csv(index=False)
        if kind == "people":
            return people
        if kind == "clips":
            return '<video src="https://sporty-clips.mlb.com/abc&#x3D;.mp4">'
        raise AssertionError(kind)

    monkeypatch.setattr(http, "cached_get", fake)
    monkeypatch.setattr(write, "DATA_JS", tmp_path / "plays.js")
    monkeypatch.setattr(write, "OUT", tmp_path / "out")
    run.build()
    text = (tmp_path / "plays.js").read_text()
    plays = json.loads(text.split("window.PLAYS = ")[1].rstrip(";\n"))
    assert plays and {p["result"] for p in plays} == {"safe", "out"}
    assert plays[0]["clip"].endswith("abc=.mp4")
    assert (tmp_path / "out" / "breakeven_by_outs.csv").exists()
    assert (tmp_path / "out" / "coaches_vs_breakeven.png").exists()
