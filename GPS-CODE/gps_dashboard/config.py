# ============================================================
# config.py — All configurable settings for the GPS Dashboard
# ============================================================

SHEET_ID = "10gdanuuqoVcURfKJL4JfHsb6OSavKVNSw9n__nfBmLo"

AFFILIATE_TABS = {
    "Rochester":      1758860640,
    "Harrisburg":     None,
    "Wilmington":     None,
    "Fredericksburg": None,
    "FCL":            None,
    "DSL":            None,
}

DEFAULT_AFFILIATE = "Rochester"

EXCLUDED_TABS = ["Roster", "Sheet1", "Instructions", "Notes", "Metadata", "Config"]

AUTO_REFRESH_SECONDS = 120
CACHE_TTL_SECONDS    = 90

PRACTICE_SPEED_HARD_CAP   = 26.0
PRACTICE_SPEED_MULTIPLIER = 1.50
DISTANCE_HARD_CAP         = 1500
HSR_HARD_CAP              = 1500

GPS_VARIABLES = [
    "Sprints",
    "Sprint Distance",
    "High Speed Running (Absolute)",
    "Acceleration",
    "Max Speed",
]

COLUMN_MAP = {
    "athlete":                          "Athlete",
    "player":                           "Athlete",
    "player name":                      "Athlete",
    "name":                             "Athlete",
    "full name":                        "Athlete",
    "date":                             "Date",
    "session date":                     "Date",
    "position":                         "Position",
    "pos":                              "Position",
    "position(s)":                      "Position",
    "position final":                   "Position",
    "position temp":                    "Position Temp",
    "session type":                     "Session Type",
    "session":                          "Session Type",
    "type":                             "Session Type",
    "activity type":                    "Session Type",
    "sprints":                          "Sprints",
    "sprint count":                     "Sprints",
    "number of sprints":                "Sprints",
    "sprint distance":                  "Sprint Distance",
    "total sprint distance":            "Sprint Distance",
    "high speed run":                   "High Speed Running (Absolute)",
    "high speed running (absolute)":    "High Speed Running (Absolute)",
    "high speed running":               "High Speed Running (Absolute)",
    "hsr":                              "High Speed Running (Absolute)",
    "hsr (absolute)":                   "High Speed Running (Absolute)",
    "high-speed running":               "High Speed Running (Absolute)",
    "acceleration":                     "Acceleration",
    "accelerations":                    "Acceleration",
    "accel":                            "Acceleration",
    "max speed":                        "Max Speed",
    "maximum speed":                    "Max Speed",
    "top speed":                        "Max Speed",
    "peak speed":                       "Max Speed",
}

DEFAULT_ROLLING_WINDOW = 14
ROLLING_WINDOW_OPTIONS = [7, 14, 28]

POSITION_GROUP_MAP = {
    "INF": "Infielder",
    "1B":  "Infielder", "2B": "Infielder", "3B": "Infielder",
    "SS":  "Infielder", "IF": "Infielder",
    "LF":  "Outfielder", "CF": "Outfielder", "RF": "Outfielder",
    "OF":  "Outfielder",
    "C":   "Catcher",
    "DH":  "DH",
    "P":   "Pitcher", "SP": "Pitcher", "RP": "Pitcher",
    "MR":  "Pitcher", "CL": "Pitcher",
}

RED_FLAG_THRESHOLDS = {
    "Sprints": {
        "self_high": 0.15, "self_low": 0.15,
        "group_high": 0.15, "group_low": 0.15,
        "min_sessions": 6,
    },
    "Sprint Distance": {
        "self_high": 0.15, "self_low": 0.15,
        "group_high": 0.15, "group_low": 0.15,
        "min_sessions": 6,
    },
    "High Speed Running (Absolute)": {
        "self_high": 0.15, "self_low": 0.15,
        "group_high": 0.15, "group_low": 0.15,
        "min_sessions": 6,
    },
    "Acceleration": {
        "self_high": 0.15, "self_low": 0.15,
        "group_high": 0.15, "group_low": 0.15,
        "min_sessions": 6,
    },
    "Max Speed": {
        "self_high": None, "self_low": None,
        "group_high": None, "group_low": None,
        "min_sessions": 6,
    },
}

SESSION_TYPE_COLORS = {
    "Game":          "#E63946",
    "Practice":      "#457B9D",
    "Scrimmage":     "#F4A261",
    "Conditioning":  "#2A9D8F",
    "Rehab":         "#9B2226",
    "Travel":        "#ADB5BD",
    "Off":           "#DEE2E6",
    "Other":         "#6C757D",
    "Unknown":       "#CED4DA",
}
SESSION_TYPE_DEFAULT_COLOR = "#6C757D"

APP_TITLE           = "GPS Dashboard"
APP_ICON            = "⚾"
DISPLAY_DATE_FORMAT = "%B %d, %Y"
TOP_FLAGS_COUNT     = 20
