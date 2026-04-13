# ============================================================
# pdf_parser.py — Game Run Volume PDF parser
# Stores all Top 5 Efforts with game dates for flag checking
# ============================================================

import re
import json
import logging
from pathlib import Path

logger          = logging.getLogger(__name__)
FTS_TO_MPH      = 0.681818
GAME_SPEEDS_DIR = Path(__file__).parent / "game_speeds"
CACHE_FILE      = Path(__file__).parent / "game_speeds" / ".pdf_cache.json"
MIN_SPEED_FTS   = 15.0
MAX_SPEED_FTS   = 40.0


def _normalize_name(name: str) -> str:
    name = str(name).lower().strip()
    name = re.sub(r'\bjr\.?\b', '', name)
    name = re.sub(r'\bsr\.?\b', '', name)
    name = re.sub(r'[.\-]', ' ', name)
    name = re.sub(r'\s+', ' ', name)
    return name.strip()


def _read_pdf_text(pdf_path: str) -> str:
    try:
        import pdfplumber
        with pdfplumber.open(pdf_path) as pdf:
            text = ""
            for page in pdf.pages:
                text += (page.extract_text() or "") + "\n"
        return text
    except Exception as e:
        logger.warning(f"Could not read {pdf_path}: {e}")
        return ""


def _is_player_name(line: str) -> bool:
    skip = ["Game Run Volume", "TOTAL YARDS", "MAX EFFORTS",
            "TOP 5 EFFORTS", "HOME TO 1B", "YTD"]
    if any(s in line for s in skip):
        return False
    if re.match(r'^[\d\s\.\(\)/@:,\-]+$', line):
        return False
    if line.startswith("YTD"):
        return False
    if re.match(r"^[A-Za-z][A-Za-z\s'\-\.]{2,}$", line) and len(line.split()) >= 2:
        return True
    return False


def _extract_speeds_from_line(line: str) -> list:
    numbers = re.findall(r'\b(\d+\.?\d*)\b', line)
    return [float(n) for n in numbers if MIN_SPEED_FTS <= float(n) <= MAX_SPEED_FTS]


def _extract_date_from_filename(pdf_path: Path) -> str:
    name = pdf_path.stem
    m = re.search(r'(\d{1,2})_(\d{1,2})_(\d{4})', name)
    if m:
        return f"{m.group(1)}/{m.group(2)}/{m.group(3)}"
    return "Unknown"


def _parse_game_date(date_str: str):
    try:
        parts = date_str.split("/")
        if len(parts) == 3:
            return (int(parts[2]), int(parts[0]), int(parts[1]))
    except Exception:
        pass
    return (0, 0, 0)


def _parse_pdf_text(text: str, pdf_path: Path = None) -> list:
    records = []

    date_match = re.search(r'(\d+/\d+/\d+)\s*\(([^)]+)\)', text)
    game_date  = date_match.group(1) if date_match else (
        _extract_date_from_filename(pdf_path) if pdf_path else "Unknown"
    )
    game_info  = date_match.group(2) if date_match else "Unknown"

    lines        = [l.strip() for l in text.split('\n') if l.strip()]
    name_indices = [i for i, l in enumerate(lines) if _is_player_name(l)]

    for idx, name_i in enumerate(name_indices):
        player_name  = lines[name_i]
        end_i        = name_indices[idx + 1] if idx + 1 < len(name_indices) else len(lines)
        block        = lines[name_i + 1: end_i]
        top5_efforts = []
        ytd_peak     = None
        in_top5      = False

        for line in block:
            if "TOP 5 EFFORTS" in line:
                in_top5 = True
                for s in _extract_speeds_from_line(line):
                    if len(top5_efforts) < 5:
                        top5_efforts.append(s)
                continue

            if in_top5:
                if any(s in line for s in ["TOTAL YARDS", "MAX EFFORTS", "YTD"]):
                    in_top5 = False
                else:
                    for s in _extract_speeds_from_line(line):
                        if len(top5_efforts) < 5:
                            top5_efforts.append(s)

            if "YTD Peak:" in line:
                m = re.search(r'YTD Peak:\s*([\d\.]+)', line)
                if m:
                    val = float(m.group(1))
                    if MIN_SPEED_FTS <= val <= MAX_SPEED_FTS:
                        if ytd_peak is None or val > ytd_peak:
                            ytd_peak = val

        if top5_efforts or ytd_peak:
            top5_mph       = [round(s * FTS_TO_MPH, 2) for s in top5_efforts]
            top_effort_mph = max(top5_mph) if top5_mph else None
            records.append({
                "name":             player_name,
                "game_date":        game_date,
                "game_info":        game_info,
                "top5_efforts_mph": top5_mph,
                "top_effort_mph":   top_effort_mph,
                "ytd_peak_mph":     round(ytd_peak * FTS_TO_MPH, 2) if ytd_peak else None,
            })

    return records


def _load_cache() -> dict:
    try:
        if CACHE_FILE.exists():
            with open(CACHE_FILE, "r") as f:
                return json.load(f)
    except Exception:
        pass
    return {}


def _save_cache(cache: dict):
    try:
        GAME_SPEEDS_DIR.mkdir(parents=True, exist_ok=True)
        with open(CACHE_FILE, "w") as f:
            json.dump(cache, f, indent=2)
    except Exception as e:
        logger.warning(f"Could not save PDF cache: {e}")


def _get_pdf_key(pdf_path: Path) -> str:
    stat = pdf_path.stat()
    return f"{pdf_path.name}_{stat.st_size}"


def load_all_game_speeds() -> tuple:
    from config import PRACTICE_SPEED_MULTIPLIER

    if not GAME_SPEEDS_DIR.exists():
        GAME_SPEEDS_DIR.mkdir(parents=True, exist_ok=True)
        return {}, {}

    pdf_files = list(GAME_SPEEDS_DIR.glob("*.pdf")) + list(GAME_SPEEDS_DIR.glob("*.PDF"))
    if not pdf_files:
        return {}, {}

    cache         = _load_cache()
    cache_updated = False

    for pdf_path in pdf_files:
        key = _get_pdf_key(pdf_path)
        if key in cache:
            continue
        text    = _read_pdf_text(str(pdf_path))
        records = _parse_pdf_text(text, pdf_path) if text.strip() else []
        cache[key] = {"filename": pdf_path.name, "records": records}
        cache_updated = True

    if cache_updated:
        _save_cache(cache)

    best_top_effort = {}
    best_ytd_peak   = {}

    for entry in cache.values():
        for r in entry.get("records", []):
            key = _normalize_name(r["name"])
            if r.get("top_effort_mph") is not None:
                if key not in best_top_effort or r["top_effort_mph"] > best_top_effort[key]:
                    best_top_effort[key] = r["top_effort_mph"]
            if r.get("ytd_peak_mph") is not None:
                if key not in best_ytd_peak or r["ytd_peak_mph"] > best_ytd_peak[key]:
                    best_ytd_peak[key] = r["ytd_peak_mph"]

    ceiling_speeds = {k: round(v * PRACTICE_SPEED_MULTIPLIER, 2) for k, v in best_top_effort.items()}
    return ceiling_speeds, dict(best_ytd_peak)


def get_game_efforts_by_athlete() -> dict:
    """
    Returns { normalized_name: [ {date, speeds_mph, top_speed}, ... ] }
    Sorted by date ascending. Used by flags.py for 7-day window check.
    """
    cache = _load_cache()
    if not cache:
        return {}

    athlete_games = {}

    for entry in cache.values():
        for r in entry.get("records", []):
            key       = _normalize_name(r["name"])
            game_date = r.get("game_date", "Unknown")
            top5_mph  = r.get("top5_efforts_mph", [])
            top_mph   = r.get("top_effort_mph")

            if not top5_mph and not top_mph:
                continue

            if key not in athlete_games:
                athlete_games[key] = []

            athlete_games[key].append({
                "date":      game_date,
                "speeds":    top5_mph,
                "top_speed": top_mph,
            })

    for key in athlete_games:
        athlete_games[key].sort(key=lambda x: _parse_game_date(x["date"]))

    return athlete_games


def get_player_game_summary() -> list:
    from config import PRACTICE_SPEED_MULTIPLIER

    cache = _load_cache()
    if not cache:
        return []

    best = {}
    for entry in cache.values():
        for r in entry.get("records", []):
            key = _normalize_name(r["name"])
            if key not in best:
                best[key] = {
                    "name":           r["name"],
                    "top_effort_mph": r.get("top_effort_mph") or 0,
                    "ytd_peak_mph":   r.get("ytd_peak_mph")   or 0,
                }
            else:
                if (r.get("top_effort_mph") or 0) > best[key]["top_effort_mph"]:
                    best[key]["top_effort_mph"] = r["top_effort_mph"]
                if (r.get("ytd_peak_mph") or 0) > best[key]["ytd_peak_mph"]:
                    best[key]["ytd_peak_mph"] = r["ytd_peak_mph"]

    rows = []
    for v in best.values():
        ceiling = round(v["top_effort_mph"] * PRACTICE_SPEED_MULTIPLIER, 2) if v["top_effort_mph"] else None
        rows.append({
            "Athlete":                v["name"],
            "Top Game Effort (mph)":  round(v["top_effort_mph"], 2) if v["top_effort_mph"] else None,
            "YTD Peak (mph)":         round(v["ytd_peak_mph"],   2) if v["ytd_peak_mph"]   else None,
            "Practice Ceiling (mph)": ceiling,
        })

    rows.sort(key=lambda x: x["YTD Peak (mph)"] or 0, reverse=True)
    return rows


def clear_pdf_cache():
    try:
        if CACHE_FILE.exists():
            CACHE_FILE.unlink()
    except Exception as e:
        logger.warning(f"Could not clear PDF cache: {e}")