# Cars Data App: Dakar-Auto and Gaaraas

Web scraping (Selenium), data cleaning, SQL database and Streamlit app. Final exam project, Data Collection.

## Repository structure
```
app.py                       Streamlit app (scrape, download raw data, dashboard, evaluation forms)
scrapers.py                  Selenium-only scrapers (headless Chrome)
cleaning.py                  Cleaning steps (same as the notebook)
database.py                  SQLite database: tables dakar_auto and gaaraas
Grace_GUEMSU_Project_fixed.ipynb   Notebook: scraping + cleaning + database
requirements.txt / packages.txt    Python packages / Chromium for Streamlit Cloud
data/
  dakar_auto_clean.csv, gaaraas_clean.csv, cars.db     created by the notebook
  raw/dakar_auto_web_scraper_raw.csv                   export of the Web Scraper extension
  raw/gaaraas_web_scraper_raw.csv                      export of the Web Scraper extension
forms/
  kobo_evaluation_form.xlsx  upload it in Kobo (XLSForm)
  google_form_builder.gs     creates the Google Form (Google Apps Script)
```

## Steps to finish
1. **Run the notebook** in Colab from top to bottom. Download the `data/` folder (left Files panel) and put it in the repository.
2. **Web Scraper (no-code):** export the two raw CSV files and save them with the exact names above in `data/raw/`.
3. **Kobo:** kf.kobotoolbox.org > New project > *Upload an XLSForm* > `forms/kobo_evaluation_form.xlsx` > Deploy > copy the survey link.
   Paste the form description (see the specification document) in the project settings.
4. **Google Forms:** script.google.com > New project > paste `forms/google_form_builder.gs` > Run `buildEvaluationForm` > copy the link from View > Logs.
   Google Forms cannot calculate the "Satisfaction level", so the thresholds are written in the help text of the rating question.
5. **Put both links** in `KOBO_FORM_URL` and `GOOGLE_FORM_URL` at the top of `app.py`.
6. **Run locally:** `pip install -r requirements.txt` then `streamlit run app.py` (Chrome must be installed for the scraping page).
7. **Deploy:** push everything to GitHub, then share.streamlit.io > New app > choose the repo and `app.py`.
   `packages.txt` installs Chromium on the server. Keep the live scraping to a few pages.
8. **Submit** the three links (app, GitHub, video) with the submission form.

## Video plan (10 minutes)
| Time | Content |
|---|---|
| 0:00 - 1:00 | Project overview, two sources, tools |
| 1:00 - 3:30 | Notebook, Dakar-Auto: containers, one advert, loop over pages, stop condition |
| 3:30 - 4:30 | Notebook, Gaaraas: selectors, safe extraction, retry on empty page |
| 4:30 - 6:00 | Cleaning: duplicates, types, placeholders, missing values (mode / mean / median) |
| 6:00 - 7:00 | SQLite database: one table per source |
| 7:00 - 8:00 | App code: `app.py`, `scrapers.py`, `database.py` |
| 8:00 - 10:00 | Demo: scrape 2 pages, download raw data, dashboard, both forms |
