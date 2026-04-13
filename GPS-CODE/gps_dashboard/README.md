# GPS Dashboard

Coach-facing Streamlit app that pulls live GPS data from Google Sheets.

---

## Quick Start

```bash
cd gps_dashboard
pip install -r requirements.txt
streamlit run app.py
```

Opens at **http://localhost:8501**

---

## Google Sheet

The app reads from:
**https://docs.google.com/spreadsheets/d/10gdanuuqoVcURfKJL4JfHsb6OSavKVNSw9n__nfBmLo/edit**

The Rochester tab GID (`1758860640`) is already wired in. Other affiliate tabs
are pulled by name automatically.

### Required: Make the sheet publicly readable

1. Open the sheet in Google Sheets
2. **File → Share → Share with others**
3. Change "Restricted" → **"Anyone with the link"**
4. Set role to **Viewer**
5. Click Done

No API key or OAuth is needed — the app uses Google's public CSV export endpoint.

---

## Auto-Refresh

Data is pulled from the sheet automatically every **120 seconds** (configurable).

- The sidebar shows a countdown to the next refresh
- **🔄 Refresh Now** forces an immediate reload at any time
- Change the interval in `config.py` → `AUTO_REFRESH_SECONDS`
- Set `AUTO_REFRESH_SECONDS = 0` to disable auto-refresh entirely

---

## Pages

| Page | What it shows |
|---|---|
| 📅 Daily Overview | Latest day's sessions, flagged athletes, flag reasons |
| 🏃 Athlete View | Individual trend charts, session history, baselines |
| 🏟️ Affiliate View | Team-level trends, session breakdowns, summary tables |
| 🚩 Red Flags | Full flag detail table, per-variable, with % vs baseline |
| ⚙️ Settings | Connection diagnostic, threshold viewer, column mapping |

---

## Configuration (config.py)

Everything editable without touching app logic:

| Setting | Key in config.py |
|---|---|
| Sheet ID | `SHEET_ID` |
| Affiliate tab names + GIDs | `AFFILIATE_TABS` |
| Auto-refresh interval | `AUTO_REFRESH_SECONDS` |
| GPS variables | `GPS_VARIABLES` |
| Column name aliases | `COLUMN_MAP` |
| Rolling window default | `DEFAULT_ROLLING_WINDOW` |
| Red flag thresholds | `RED_FLAG_THRESHOLDS` |
| Position group mapping | `POSITION_GROUP_MAP` |
| Session type colors | `SESSION_TYPE_COLORS` |

---

## Finding Tab GIDs

Each tab's GID appears in the URL when you click that tab in Google Sheets:

```
...spreadsheets/d/<SHEET_ID>/edit#gid=1758860640
                                        ^^^^^^^^^^
                                        this is the GID
```

Add each GID to `AFFILIATE_TABS` in `config.py` for fastest loading.
Tabs without a known GID fall back to name-based loading automatically.

---

## Diagnosing Column Issues

If GPS variables aren't showing up:

1. Go to **⚙️ Settings** in the app
2. Click **🔍 Run Diagnostic**
3. The diagnostic shows every column name the sheet returns
4. Add any missing column names to `COLUMN_MAP` in `config.py`

---

## Project Structure

```
gps_dashboard/
│
├── app.py               ← Entry point, Daily Overview, Settings, auto-refresh
├── config.py            ← All settings and thresholds
├── data_loader.py       ← Google Sheet fetch pipeline
├── data_processing.py   ← Baselines, position groups, filters
├── flags.py             ← Red flag detection
├── charts.py            ← Plotly charts
├── utils.py             ← UI helpers
│
├── pages/
│   ├── athlete_view.py
│   ├── affiliate_view.py
│   └── red_flags.py
│
├── requirements.txt
└── README.md
```

---

## Running in Spyder

1. Open **Spyder → IPython Console** or the **Terminal** panel
2. Navigate to the project folder:
   ```
   cd path/to/gps_dashboard
   ```
3. Run:
   ```
   streamlit run app.py
   ```
4. The app opens in your browser automatically

Edit any `.py` file in Spyder → save → the browser reflects changes on next interaction.
Use **🔄 Refresh Now** in the sidebar to reload data after edits to `config.py`.
