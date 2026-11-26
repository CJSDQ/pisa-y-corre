import numpy as np

from .model import K_DEFAULT, game_chance, race

FIRST = ["Ramón", "Julio", "Pedro", "Elvis", "Wander", "Yordan", "Carlos", "Luis", "Marcos", "Jeremy",
         "Andrés", "Ketel", "Teoscar", "Amed", "Dylan", "Mason", "Tyler", "Bobby", "Jake", "Cody"]
LAST = ["Almonte", "Peguero", "Familia", "Rosario", "Mejía", "Encarnación", "Paulino", "Batista",
        "Santana", "Tejada", "Valdez", "Nova", "Ureña", "Polanco", "Brooks", "Carter", "Hayes",
        "Nolan", "Pierce", "Walsh"]
TEAMS = ["NYY", "BOS", "TOR", "TB", "BAL", "CLE", "DET", "KC", "MIN", "CWS", "HOU", "SEA", "TEX",
         "LAA", "ATH", "ATL", "PHI", "NYM", "MIA", "WSH", "CHC", "MIL", "STL", "CIN", "PIT", "LAD",
         "SD", "SF", "AZ", "COL"]
POS_ANGLE = {"LF": (-42, -20), "CF": (-14, 14), "RF": (20, 42)}


def plays(n=240, seed=7):
    rng = np.random.default_rng(seed)
    name = lambda: f"{rng.choice(FIRST)} {rng.choice(LAST)}"
    country = lambda: "Dominican Republic" if rng.random() < 0.3 else "USA"
    out = []
    K = {**K_DEFAULT, "calibIntercept": 2.4, "calibSlope": 2.2}
    while len(out) < n:
        pos = rng.choice(list(POS_ANGLE))
        ang = np.radians(rng.uniform(*POS_ANGLE[pos]))
        dist = rng.uniform(200, 340)
        x, y = float(dist * np.sin(ang)), float(dist * np.cos(ang))
        speed, arm = float(rng.normal(27.2, 1.3)), float(rng.normal(87, 4.5))
        d = {"sprint_speed": [speed], "x_ft": [x], "y_ft": [y], "arm_mph": [arm]}
        p = float(race(d, K)["p_safe"][0])
        want_out = len(out) % 2 == 1
        if want_out and rng.random() > 1 - p + 0.02:
            continue
        if not want_out and rng.random() > p:
            continue
        top = bool(rng.random() < 0.5)
        bat, fld = rng.choice(TEAMS, 2, replace=False)
        out.append({
            "id": f"demo-{len(out)}", "date": f"2026-0{rng.integers(4, 10)}-{rng.integers(10, 29)}",
            "game_type": "R", "bat_team": str(bat), "fld_team": str(fld),
            "inning": int(rng.integers(1, 10)), "half": "top" if top else "bottom",
            "outs": int(rng.integers(0, 2)),
            "score": {"bat": int(rng.integers(0, 6)), "fld": int(rng.integers(0, 6))},
            "bases": {"first": bool(rng.random() < 0.3), "second": bool(rng.random() < 0.25)},
            "runner": {"name": name(), "sprint_speed": round(speed, 1), "imputed": False, "country": country()},
            "batter": {"name": name(), "country": country()},
            "fielder": {"name": name(), "pos": str(pos), "arm_mph": round(arm, 1), "imputed": False,
                        "country": country()},
            "ball": {"type": "fly_ball", "x": round(x, 1), "y": round(y, 1),
                     "ev": round(float(rng.normal(94, 5)), 1), "la": round(float(rng.uniform(24, 42)), 1),
                     "alignment": "Standard"},
            "result": "out" if want_out else "safe",
            "description": None, "clip": None, "p_model": None,
        })
    real_safe = 0.95
    model = {"K": K, "n": 0, "n_out": 0, "real_safe_rate": real_safe, "seasons": "demo",
             "metrics": None, "coefs": None}
    for pl in out:
        pl["p_model"] = round(float(race({"sprint_speed": [pl["runner"]["sprint_speed"]],
                                          "x_ft": [pl["ball"]["x"]], "y_ft": [pl["ball"]["y"]],
                                          "arm_mph": [pl["fielder"]["arm_mph"]]}, K)["p_safe"][0]), 5)
    ref = {"speed": {"min": 24.4, "max": 30.0, "avg": 27.2}, "arm": {"min": 77.0, "max": 97.0, "avg": 87.0},
           "dist": {"min": 200.0, "max": 340.0, "avg": 270.0}}
    return out, model, ref
