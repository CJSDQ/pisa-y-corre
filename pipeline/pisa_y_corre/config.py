from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PIPELINE = ROOT / "pipeline"
CACHE = PIPELINE / "cache"
OUT = PIPELINE / "out"
DATA_JS = ROOT / "data" / "plays.js"

SEASONS = [2024, 2025, 2026]
SEASON_WINDOW = ("03-15", "11-15")
CHUNK_DAYS = 4
SAVANT_ROW_CAP = 25000
GAME_TYPES = ["R", "F", "D", "L", "W"]
POSTSEASON = {"F": "Wild Card", "D": "Serie Divisional", "L": "Serie de Campeonato", "W": "Serie Mundial"}

TAG_EVENTS = {"sac_fly", "field_out", "sac_fly_double_play", "double_play"}
AIR_BALLS = {"fly_ball", "line_drive", "popup"}
OF_LOCATIONS = {7: "LF", 8: "CF", 9: "RF"}
MIN_DEPTH_FT = 150

POOL_SAFE_MAX = 1500
SEED = 20261125
RECENT_DAYS_UNCACHED = 2
WORKERS = 6
USER_AGENT = "pisa-y-corre data pipeline (github.com/CJSDQ/pisa-y-corre)"

HOME_COUNTRY = "Dominican Republic"
