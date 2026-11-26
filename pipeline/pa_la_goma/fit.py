import numpy as np
import pandas as pd

from .config import SEED
from .model import FIT_PARAMS, K_DEFAULT, race, sigmoid


def logit_fit(X: np.ndarray, y: np.ndarray, iters: int = 50):
    X = np.column_stack([np.ones(len(X)), X])
    beta = np.zeros(X.shape[1])
    for _ in range(iters):
        p = sigmoid(X @ beta)
        w = np.clip(p * (1 - p), 1e-9, None)
        H = X.T @ (X * w[:, None])
        step = np.linalg.solve(H, X.T @ (y - p))
        beta += step
        if np.max(np.abs(step)) < 1e-10:
            break
    se = np.sqrt(np.diag(np.linalg.inv(H)))
    return beta, se


def scores(y, p):
    p = np.clip(p, 1e-9, 1 - 1e-9)
    return {"log_loss": float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))),
            "brier": float(np.mean((p - y) ** 2)),
            "auc": auc(y, p)}


def auc(y, p):
    r = pd.Series(p).rank().to_numpy()
    n1, n0 = y.sum(), len(y) - y.sum()
    return float((r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)) if n1 and n0 else float("nan")


def calibrate(sends: pd.DataFrame):
    y = (sends["lab"] == "safe").to_numpy(int)
    margin = race(sends)["margin"]
    beta, se = logit_fit(margin[:, None], y)
    K = {**K_DEFAULT, **dict(zip(FIT_PARAMS, map(float, beta)))}

    folds = np.random.default_rng(SEED).integers(0, 5, len(y))
    cv_p = np.empty(len(y))
    base_p = np.empty(len(y))
    for f in range(5):
        tr, te = folds != f, folds == f
        b, _ = logit_fit(margin[tr][:, None], y[tr])
        cv_p[te] = sigmoid(b[0] + b[1] * margin[te])
        base_p[te] = y[tr].mean()
    metrics = {"base_rate": scores(y, base_p), "hand_set": scores(y, race(sends)["p_safe"]),
               "fitted_cv": scores(y, cv_p)}
    coefs = {"intercept": [float(beta[0]), float(se[0])], "slope": [float(beta[1]), float(se[1])]}
    return K, metrics, coefs


def pieces(sends: pd.DataFrame) -> pd.DataFrame:
    r = race(sends)
    X = np.column_stack([r["t_home"], r["t_throw"], (sends["outs_when_up"] == 1).to_numpy(float),
                         (sends["bb_type"] == "line_drive").to_numpy(float)])
    y = (sends["lab"] == "safe").to_numpy(int)
    names = ["runner_time_s", "throw_time_s", "one_out", "line_drive"]
    keep = [i for i in range(X.shape[1]) if np.ptp(X[:, i]) > 0]
    beta, se = logit_fit(X[:, keep], y)
    names = ["intercept"] + [names[i] for i in keep]
    return pd.DataFrame({"term": names, "estimate": beta, "se": se, "z": beta / se}).round(4)


def breakeven(labeled: pd.DataFrame, re: pd.DataFrame) -> pd.DataFrame:
    re_map = {(s, int(o)): v for s, o, v in re[["state", "outs", "re"]].itertuples(index=False)}
    d = labeled[labeled["lab"].isin(["safe", "out", "held"]) & labeled["end_outs"].notna()].copy()
    d["value"] = [r + (0.0 if o >= 3 else re_map.get((s, int(o)), np.nan))
                  for r, o, s in zip(d["end_runs"], d["end_outs"], d["end_state"])]
    rows = []
    for outs, g in d.groupby("outs_when_up"):
        v = g.groupby("lab")["value"].mean()
        n = g["lab"].value_counts()
        sends = n.get("safe", 0) + n.get("out", 0)
        be = (v.get("held") - v.get("out")) / (v.get("safe") - v.get("out")) if {"held", "out", "safe"} <= set(v.index) else np.nan
        rows.append({"outs": int(outs), "chances": int(len(g)), "sends": int(sends),
                     "send_rate": sends / len(g), "send_success": n.get("safe", 0) / sends if sends else np.nan,
                     "value_safe": v.get("safe"), "value_out": v.get("out"), "value_hold": v.get("held"),
                     "breakeven": be})
    return pd.DataFrame(rows)
