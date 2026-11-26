import io
import json

import pandas as pd

from . import http


def _csv(kind, yr, url):
    text = http.cached_get(kind, str(yr), url, "csv")
    return pd.read_csv(io.StringIO(text)) if text.strip() else pd.DataFrame()


def sprint_speed(yr) -> pd.DataFrame:
    d = _csv("sprint", yr, "https://baseballsavant.mlb.com/leaderboard/sprint_speed"
             f"?year={yr}&position=&team=&min=0&csv=true")
    return pd.DataFrame({"season": yr, "id": d["player_id"], "sprint_speed": d["sprint_speed"],
                         "runs": d.get("competitive_runs")})


def arm_strength(yr) -> pd.DataFrame:
    d = _csv("arm", yr, "https://baseballsavant.mlb.com/leaderboard/arm-strength"
             f"?type=player&year={yr}&minThrows=0&pos=&team=&csv=true")
    arm = d["arm_of"].where(d["arm_of"].notna(), d.get("arm_overall"))
    return pd.DataFrame({"season": yr, "id": d["player_id"], "arm_mph": arm,
                         "of_throws": d.get("total_throws_of")})


def people(ids) -> pd.DataFrame:
    ids = sorted({int(i) for i in ids if pd.notna(i)})
    out = []
    for i in range(0, len(ids), 150):
        batch = ",".join(map(str, ids[i:i + 150]))
        url = ("https://statsapi.mlb.com/api/v1/people"
               f"?personIds={batch}&fields=people,id,fullName,birthCountry")
        j = json.loads(http.cached_get("people", "ids_" + batch, url, "json") or "{}")
        out += j.get("people", [])
    return pd.DataFrame(out, columns=["id", "fullName", "birthCountry"])


def attach(sends: pd.DataFrame, seasons) -> pd.DataFrame:
    spd = pd.concat([sprint_speed(y) for y in seasons])
    arm = pd.concat([arm_strength(y) for y in seasons])
    d = sends.merge(spd[["season", "id", "sprint_speed"]].rename(columns={"id": "runner_id"}),
                    on=["season", "runner_id"], how="left")
    d = d.merge(arm[["season", "id", "arm_mph"]].rename(columns={"id": "fielder_id"}),
                on=["season", "fielder_id"], how="left")
    d["speed_imputed"] = d["sprint_speed"].isna()
    d["arm_imputed"] = d["arm_mph"].isna()
    regulars = spd[spd["runs"].fillna(0) >= 10]["sprint_speed"]
    d["sprint_speed"] = d["sprint_speed"].fillna(regulars.mean())
    d["arm_mph"] = d["arm_mph"].fillna(arm["arm_mph"].mean())
    who = people(pd.concat([d["runner_id"], d["fielder_id"], d["batter"]]))
    names = dict(zip(who["id"], who["fullName"]))
    country = dict(zip(who["id"], who["birthCountry"]))
    for role, col in (("runner", "runner_id"), ("fielder", "fielder_id"), ("batter", "batter")):
        d[f"{role}_name"] = d[col].map(names)
        d[f"{role}_country"] = d[col].map(country)
    ref = {
        "speed": _ref(regulars),
        "arm": _ref(arm[arm["of_throws"].fillna(0) >= 20]["arm_mph"]),
        "dist": _ref(pd.Series((d["x_ft"] ** 2 + d["y_ft"] ** 2) ** 0.5)),
    }
    return d, ref


def _ref(s: pd.Series) -> dict:
    s = s.dropna()
    return {"min": round(float(s.quantile(0.02)), 1), "max": round(float(s.quantile(0.98)), 1),
            "avg": round(float(s.mean()), 1)}
