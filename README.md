# AQU-01 Anoxic Event Prediction in Aquaponics Catfish Ponds

**Course:** Computer Programming 1, Technological University of the Philippines Manila
**Student:** Renier L. Cajida, BSECE 1-D, TUPM-26-1243
**Topic ID:** AQU-01 (Pillar 3, Aquaculture and Hydrobiology)

A Flask research application that cleans IoT water-quality data from two catfish ponds, screens for low dissolved-oxygen (DO) events, and presents statistics, three graphs and two playable animations behind a sign-in.

## Dataset
- **Source:** Udanor et al., "An internet of things labelled dataset for aquaponics fish pond water quality monitoring system", *Data in Brief* 43 (2022) 108400.
- **URL:** https://www.kaggle.com/datasets/ogbuokiriblessing/sensor-based-aquaponics-fish-pond-datasets
- **License:** CC BY 4.0 (as shown on the Kaggle page).
- **Variables:** temperature (C), turbidity (NTU), dissolved oxygen (labelled g/ml, treated as mg/L), pH. Ammonia and nitrate are loaded but excluded from the analysis (unreliable gas-sensor values).
- **Unique filter:** Ponds 3 and 4 only (`IoTPond3.csv`, `IoTPond4.csv`), 19 June to 12 October 2021, rows with a full timestamp and plausible values (DO 0 to 20, temperature 15 to 40, pH 5 to 10).
- The raw CSVs are copied unchanged into `data/original/`. If they are missing, download them from the Kaggle page above and place them there.

## Features
**Retained from Activity 10:** Flask app factory, Jinja2 templates with `base.html`, WTForms, SQLAlchemy models, SQLite in `instance/`, static CSS.
**New:** animated Sign Up / Sign In / Sign Out, CSRF protection, hashed passwords, duplicate-email prevention, protected routes, an eight-stage analysis pipeline, a research dashboard, three static PNG graphs, two Plotly animations with Play and Pause, CSV tables.

Pages: Home, Sign Up, Sign In, Research Dashboard, Dataset/Analysis View, About/Methodology, Sign Out.

## Setup (Windows PowerShell)
```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Secret key
The key is read from the `SECRET_KEY` environment variable, never stored in code. `.env.example` shows the placeholder.
```powershell
$env:SECRET_KEY = (python -c "import secrets; print(secrets.token_hex(32))")
```
If it is not set the app starts with a clearly marked development placeholder.

## Database initialisation
Nothing to do: on first launch the app creates an **empty** `instance/accounts.db`. No real accounts are included in the repository or the zip.

## Launch
```powershell
py app.py
```
Open http://127.0.0.1:5000

## Using the app
1. **Register:** Sign up, then Sign in.
2. **Regenerate analysis:** on the Research Dashboard press **Run Analysis** / **Refresh Results**. All eight stages run (about 4 to 20 s depending on the computer).
3. **Playback:** scroll to Animations and press **Play** or **Pause** (the slider scrubs frames).
4. **Sign out:** use the Sign out button (POST with CSRF token).

Pipeline command without the web app: `py -m analysis.pipeline`

## Folder map
```
app.py  models.py  forms.py  requirements.txt  .env.example
analysis/   config, loader, cleaner, stats, visuals, pipeline
templates/  static/ (css, js only)
data/original/  data/cleaned/
outputs/static/  outputs/animations/  outputs/tables/
```
Graphs, animations and tables are served only through login-protected routes (`/outputs/...`).

## Known limitations
- Only two ponds and one season; results are screening, not a deployed forecast.
- The DO unit label (g/ml) is treated as mg/L; there is no second probe to confirm calibration.
- Pond 4's September low readings may be sustained hypoxia or probe drift; the data cannot tell which.
- Ammonia and nitrate readings are excluded.
- Readings are autocorrelated, so t-statistics overstate certainty; effect sizes are reported.
- Cleaned CSV is about 22 MB (under the GitHub 100 MB limit).
