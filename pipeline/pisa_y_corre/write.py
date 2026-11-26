import json
import math
from datetime import date

import pandas as pd

from .config import DATA_JS, HOME_COUNTRY, OUT, POSTSEASON


def _num(v, nd=1):
    return None if v is None or (isinstance(v, float) and math.isnan(v)) else round(float(v), nd)


def _str(v):
    return None if v is None or (isinstance(v, float) and math.isnan(v)) else str(v)


def play_obj(r) -> dict:
    top = r["inning_topbot"] == "Top"
    return {
        "id": _str(r["play_id"]) or f"{r['game_pk']}-{r['at_bat_number']}",
        "date": str(r["game_date"])[:10],
        "game_type": r["game_type"],
        "bat_team": r["away_team"] if top else r["home_team"],
        "fld_team": r["home_team"] if top else r["away_team"],
        "inning": int(r["inning"]),
        "half": "top" if top else "bottom",
        "outs": int(r["outs_when_up"]),
        "score": {"bat": int(r["bat_score"]), "fld": int(r["fld_score"])},
        "bases": {"first": bool(pd.notna(r["on_1b"])), "second": bool(pd.notna(r["on_2b"]))},
        "runner": {"name": _str(r["runner_name"]), "sprint_speed": _num(r["sprint_speed"]),
                   "imputed": bool(r["speed_imputed"]), "country": _str(r["runner_country"])},
        "batter": {"name": _str(r["batter_name"]), "country": _str(r["batter_country"])},
        "fielder": {"name": _str(r["fielder_name"]), "pos": r["pos"], "arm_mph": _num(r["arm_mph"]),
                    "imputed": bool(r["arm_imputed"]), "country": _str(r["fielder_country"])},
        "ball": {"type": r["bb_type"], "x": _num(r["x_ft"]), "y": _num(r["y_ft"]),
                 "ev": _num(r["launch_speed"]), "la": _num(r["launch_angle"]),
                 "alignment": _str(r.get("of_fielding_alignment"))},
        "result": r["lab"],
        "description": _str(r["des"]),
        "clip": _str(r.get("clip")),
        "p_model": _num(r["p_model"], 5),
    }


def write_js(plays, meta, model):
    DATA_JS.parent.mkdir(parents=True, exist_ok=True)
    body = (f"// Generado por pipeline/run.py el {date.today()}. No editar a mano.\n"
            f"window.PLAYS_META = {json.dumps(meta, ensure_ascii=False)};\n"
            f"window.MODEL = {json.dumps(model, ensure_ascii=False)};\n"
            f"window.PLAYS = {json.dumps(plays, ensure_ascii=False, separators=(',', ':'))};\n")
    DATA_JS.write_text(body, encoding="utf-8")


def meta_for(plays, ref, seasons, demo=False):
    home = sum(1 for p in plays if HOME_COUNTRY in (p["runner"]["country"], p["fielder"]["country"]))
    return {"demo": demo, "seasons": f"{min(seasons)}-{max(seasons)}", "built": str(date.today()),
            "ref": ref, "n_safe": sum(p["result"] == "safe" for p in plays),
            "n_out": sum(p["result"] == "out" for p in plays),
            "n_postseason": sum(p["game_type"] != "R" for p in plays),
            "n_home_country": home, "home_country": HOME_COUNTRY, "game_types": POSTSEASON}


def write_tables(**tables):
    OUT.mkdir(parents=True, exist_ok=True)
    for name, obj in tables.items():
        if isinstance(obj, pd.DataFrame):
            obj.to_csv(OUT / f"{name}.csv", index=False)
        else:
            (OUT / f"{name}.json").write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")


def chart_breakeven(be: pd.DataFrame):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    bg, ink, dim, accent = "#f3efe6", "#1d2a33", "#8a958f", "#e2552b"
    fig, ax = plt.subplots(figsize=(8, 4.5), facecolor=bg)
    ax.set_facecolor(bg)
    x = range(len(be))
    ax.bar([i - 0.2 for i in x], be["send_rate"] * 100, 0.4, color=dim, label="Lo mandan")
    ax.bar([i + 0.2 for i in x], be["send_success"] * 100, 0.4, color=ink, label="Anota al mandarlo")
    ax.hlines(be["breakeven"] * 100, [i - 0.45 for i in x], [i + 0.45 for i in x],
              color=accent, linewidth=3, label="Punto de equilibrio")
    ax.set_xticks(list(x), [f"{o} out" + ("s" if o != 1 else "") for o in be["outs"]], color=ink)
    ax.set_ylim(0, 105)
    ax.set_ylabel("%", color=ink)
    ax.tick_params(colors=ink)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.legend(frameon=False, labelcolor=ink, loc="lower right")
    ax.set_title("Pisa y corre desde tercera: coaches contra el punto de equilibrio", color=ink, loc="left")
    fig.tight_layout()
    fig.savefig(OUT / "coaches_vs_breakeven.png", dpi=150)
    plt.close(fig)
