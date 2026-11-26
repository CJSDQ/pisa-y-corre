import numpy as np

MPH_TO_FPS = 1.4667
GRAVITY_FPS2 = 32.174
BASE_PATH_FT = 90.0

K_DEFAULT = {
    "react": 0.10,
    "accel": 0.45,
    "speedFactor": 1.00,
    "transfer": 0.85,
    "throwCarry": 0.80,
    "tagTime": 0.12,
    "hangScale": 1.00,
    "fallbackEv": 90.0,
    "fallbackLa": 30.0,
    "calibIntercept": 0.0,
    "calibSlope": 1 / 0.28,
}
FIT_PARAMS = ("calibIntercept", "calibSlope")


def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-z))


def hang_time(ev, la, K=K_DEFAULT):
    ev = np.where(np.isnan(ev) | (ev <= 0), K["fallbackEv"], ev)
    la = np.where(np.isnan(la), K["fallbackLa"], la)
    vy = ev * MPH_TO_FPS * np.sin(np.radians(la))
    return np.clip(2 * vy / GRAVITY_FPS2 * K["hangScale"], 1.5, 7.0)


def race(d, K=K_DEFAULT):
    speed = np.asarray(d["sprint_speed"], float) * K["speedFactor"]
    t_home = K["react"] + K["accel"] + BASE_PATH_FT / speed
    throw_dist = np.hypot(np.asarray(d["x_ft"], float), np.asarray(d["y_ft"], float))
    t_throw = throw_dist / (np.asarray(d["arm_mph"], float) * MPH_TO_FPS * K["throwCarry"])
    t_ball = K["transfer"] + t_throw + K["tagTime"]
    margin = t_ball - t_home
    p_safe = sigmoid(K["calibIntercept"] + K["calibSlope"] * margin)
    return {"t_home": t_home, "t_throw": t_throw, "throw_dist": throw_dist,
            "t_ball": t_ball, "margin": margin, "p_safe": p_safe}


def game_chance(p_real, real_safe_rate):
    odds = p_real / (1 - p_real) * (1 - real_safe_rate) / real_safe_rate
    return odds / (1 + odds)
