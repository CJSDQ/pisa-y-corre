import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd

from pisa_y_corre import clips, demo, feeds, fit, players, statcast, write
from pisa_y_corre.config import POOL_SAFE_MAX, SEASONS, SEED
from pisa_y_corre.model import race


def log(msg):
    print(msg, flush=True)


def build_demo():
    plays, model, ref = demo.plays()
    write.write_js(plays, write.meta_for(plays, ref, [2026], demo=True), model)
    log(f"Datos de demostración: {len(plays)} jugadas en data/plays.js")


def build():
    log("1/6 Statcast: turnos desde Baseball Savant")
    pa = statcast.plate_appearances()
    re = statcast.re24(pa)
    cands = statcast.candidates(pa)
    log(f"    {len(pa):,} turnos, {len(cands):,} elevados al outfield con corredor en tercera")

    log("2/6 Etiquetas desde el feed de MLB")
    lab = feeds.label_all(cands)
    counts = lab["lab"].value_counts()
    log("    " + ", ".join(f"{k} {v}" for k, v in counts.items()))

    log("3/6 Velocidad, brazo y país de nacimiento")
    sends = lab[lab["lab"].isin(["safe", "out"])].copy()
    sends, ref = players.attach(sends, SEASONS)

    log("4/6 Calibración del modelo")
    K, metrics, coefs = fit.calibrate(sends)
    sends["p_model"] = race(sends, K)["p_safe"]
    terms = fit.pieces(sends)
    be = fit.breakeven(lab, re)
    teams = team_table(lab)
    log(f"    logit P = {coefs['intercept'][0]:.2f} + {coefs['slope'][0]:.3f} * margen; "
        f"Brier CV {metrics['fitted_cv']['brier']:.4f} vs {metrics['base_rate']['brier']:.4f}")

    log("5/6 Pool y videos")
    outs = sends[sends["lab"] == "out"]
    safes = sends[sends["lab"] == "safe"]
    safes = safes.sample(min(POOL_SAFE_MAX, len(safes)), random_state=SEED)
    pool = pd.concat([outs, safes])
    found = clips.lookup(pool["play_id"].dropna().unique())
    pool["clip"] = pool["play_id"].map(found)
    for p in pool["play_id"].dropna():
        local = Path(__file__).resolve().parents[1] / "clips" / f"{p}.mp4"
        if local.exists():
            pool.loc[pool["play_id"] == p, "clip"] = f"clips/{p}.mp4"

    log("6/6 Escribiendo data/plays.js y pipeline/out/")
    plays = [write.play_obj(r) for _, r in pool.iterrows()]
    real_safe = float((sends["lab"] == "safe").mean())
    model = {"K": K, "n": int(len(sends)), "n_out": int(len(outs)), "real_safe_rate": real_safe,
             "seasons": f"{min(SEASONS)}-{max(SEASONS)}", "metrics": metrics, "coefs": coefs}
    write.write_js(plays, write.meta_for(plays, ref, SEASONS), model)
    write.write_tables(model_fit=model, model_terms=terms, breakeven_by_outs=be, team_decisions=teams,
                       re24=re, label_counts=counts.rename_axis("label").reset_index(name="n"),
                       sends=sends.drop(columns=["des"], errors="ignore"))
    write.chart_breakeven(be)
    log(f"    {len(plays)} jugadas ({len(outs)} outs), {sum(1 for p in plays if p['clip'])} con video")


def team_table(lab):
    d = lab[lab["lab"].isin(["safe", "out", "held"])].copy()
    d["bat_team"] = np.where(d["inning_topbot"] == "Top", d["away_team"], d["home_team"])
    g = d.groupby(["season", "bat_team", "outs_when_up"])["lab"]
    t = g.value_counts().unstack(fill_value=0).reset_index()
    for c in ("safe", "out", "held"):
        if c not in t:
            t[c] = 0
    t["chances"] = t["safe"] + t["out"] + t["held"]
    t["send_rate"] = (t["safe"] + t["out"]) / t["chances"]
    return t


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true", help="escribe datos inventados sin red")
    args = ap.parse_args()
    build_demo() if args.demo else build()
