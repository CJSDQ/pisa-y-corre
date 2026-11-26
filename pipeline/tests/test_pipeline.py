import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pisa_y_corre import feeds, fit, statcast
from pisa_y_corre.model import K_DEFAULT, game_chance, race


def runner(rid, origin, end, is_out=False, out_base=None, credits=()):
    return {"details": {"runner": {"id": rid}},
            "movement": {"originBase": origin, "start": origin, "end": end, "isOut": is_out, "outBase": out_base},
            "credits": list(credits)}


def play(runners, outs):
    return {"about": {"atBatIndex": 4}, "count": {"outs": outs}, "runners": runners,
            "playEvents": [{"isPitch": True, "playId": "a"}, {"isPitch": True, "playId": "b"}]}


BATTER_OUT = runner(1, None, None, True, "1B", [{"credit": "f_putout", "position": {"abbreviation": "CF"}}])
ASSIST = {"credit": "f_assist_of", "position": {"abbreviation": "RF"}}


def test_sac_fly_is_safe():
    p = play([BATTER_OUT, runner(9, "3B", "score")], 1)
    assert feeds.label(p, 9) == "safe"
    assert feeds.end_state(p, {"1B": None, "2B": None, "3B": 9}) == (1, 1, "000")


def test_thrown_out_at_home_needs_outfield_assist():
    p = play([BATTER_OUT, runner(9, "3B", None, True, "4B", [ASSIST])], 2)
    assert feeds.label(p, 9) == "out"
    q = play([BATTER_OUT, runner(9, "3B", None, True, "4B", [{"credit": "f_assist", "position": {"abbreviation": "C"}}])], 2)
    assert feeds.label(q, 9) == "out_other"


def test_runner_not_in_feed_is_held_and_stays():
    p = play([BATTER_OUT], 1)
    assert feeds.label(p, 9) == "held"
    assert feeds.end_state(p, {"1B": 5, "2B": None, "3B": 9}) == (0, 1, "101")


def test_trailing_runner_advance_counts_in_end_state():
    p = play([BATTER_OUT, runner(9, "3B", "score"), runner(5, "1B", "2B")], 1)
    assert feeds.end_state(p, {"1B": 5, "2B": None, "3B": 9}) == (1, 1, "010")


def test_error_wins():
    p = play([BATTER_OUT, runner(9, "3B", "score", credits=[{"credit": "f_throwing_error"}])], 1)
    assert feeds.label(p, 9) == "error"


def test_last_play_id():
    assert feeds.last_play_id(play([], 1)) == "b"


def test_logit_recovers_coefficients():
    rng = np.random.default_rng(1)
    x = rng.normal(0, 1, 20000)
    y = (rng.random(20000) < 1 / (1 + np.exp(-(1.5 + 0.8 * x)))).astype(int)
    beta, se = fit.logit_fit(x[:, None], y)
    assert abs(beta[0] - 1.5) < 0.1 and abs(beta[1] - 0.8) < 0.1 and (se > 0).all()


def test_race_deep_fly_favors_runner():
    deep = race({"sprint_speed": [28.0], "x_ft": [0.0], "y_ft": [330.0], "arm_mph": [85.0]})
    shallow = race({"sprint_speed": [25.0], "x_ft": [0.0], "y_ft": [210.0], "arm_mph": [95.0]})
    assert deep["margin"][0] > 0 > shallow["margin"][0]
    assert deep["p_safe"][0] > 0.5 > shallow["p_safe"][0]


def test_game_chance_is_even_at_real_rate():
    assert abs(game_chance(0.95, 0.95) - 0.5) < 1e-12


def test_candidates_and_re24():
    base = dict(game_pk=1, game_date="2025-05-01", game_type="R", pitch_number=1, des="Sac fly",
                bb_type="fly_ball", hit_location=8, hc_x=125.42, hc_y=78.27, launch_speed=95,
                launch_angle=30, hit_distance_sc=300, on_1b=np.nan, on_2b=np.nan, on_3b=99,
                outs_when_up=0, inning=3, inning_topbot="Top", home_team="SD", away_team="LAD",
                bat_score=0, fld_score=0, post_bat_score=1, batter=7, fielder_7=70, fielder_8=80,
                fielder_9=90, of_fielding_alignment="Standard", events="sac_fly", at_bat_number=10)
    rows = [base,
            {**base, "at_bat_number": 11, "on_3b": np.nan, "events": "single", "bb_type": "line_drive",
             "outs_when_up": 1, "bat_score": 1, "post_bat_score": 1},
            {**base, "at_bat_number": 12, "outs_when_up": 2, "des": "Fielding error"}]
    pa = pd.DataFrame(rows)
    c = statcast.candidates(pa)
    assert len(c) == 1 and c.loc[0, "pos"] == "CF" and c.loc[0, "fielder_id"] == 80
    assert abs(c.loc[0, "y_ft"] - 300) < 1e-9
    re = statcast.re24(pa)
    assert re.set_index(["state", "outs"]).loc[("001", 0), "re"] == 1
