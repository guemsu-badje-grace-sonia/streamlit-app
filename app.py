import os
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from database import count_rows, init_db, load_table, save_dataframe

# ---------- Settings: paste your two form links here ----------
KOBO_FORM_URL = "https://ee.kobotoolbox.org/x/KzWYnxLh"
GOOGLE_FORM_URL = "https://docs.google.com/forms/d/e/1FAIpQLSefaxKTjuI9O5PrODr_vW4zLJTpS0v-V2EtjdKZellk0Q6b3g/viewform"

RAW_FILES = {  # raw data exported from the Web Scraper extension (no cleaning)
    "Dakar-Auto": "selenium_dakar_cars",
    "Gaaraas": "selenium_gaaraas_carse",
}
TABLES = {"Dakar-Auto": "dakar_auto", "Gaaraas": "gaaraas"}

st.set_page_config(page_title="Cars Data App", page_icon="🚗", layout="wide")
st.markdown("""
<style>
  [data-testid="stSidebar"] {background-color: #1f3b57;}
  [data-testid="stSidebar"] * {color: #ffffff !important;}
  .block-container {padding-top: 2rem;}
</style>""", unsafe_allow_html=True)

init_db()

# ---------- Sidebar ----------
st.sidebar.header("User Input Features")
n_pages = st.sidebar.selectbox("Number of pages to scrape", [1, 2, 3, 5, 10], index=1)
option = st.sidebar.selectbox("Options", [
    "Scrape data using Selenium",
    "Download raw scraped data (Web Scraper)",
    "Dashboard of the data",
    "Evaluate the App",
])

st.title("🚗 Cars Data App")
st.write("This app scrapes car listings from **Dakar-Auto** and **Gaaraas** over several pages, "
         "stores them in a SQL database, lets you download the raw data and shows a dashboard of the cleaned data.")
st.caption("Python libraries: selenium, pandas, sqlite3, matplotlib, streamlit  |  "
           "Sources: [Dakar-Auto](https://dakar-auto.com/senegal/voitures-4?&page=1) · "
           "[Gaaraas](https://www.gaaraas.com/fr/users/dakar-auto?page=1)")
st.divider()


def show_table(df, title):
    st.subheader(title)
    st.write(f"Data dimension: {df.shape[0]} rows and {df.shape[1]} columns.")
    st.dataframe(df, use_container_width=True)


# ---------- 1. Scrape ----------
if option == "Scrape data using Selenium":
    source = st.radio("Data source", list(TABLES), horizontal=True)
    st.info(f"The first {n_pages} page(s) of {source} will be scraped with Selenium, cleaned and saved in the database.")
    if st.button(f"Scrape {source}"):
        from cleaning import clean_dakar_auto, clean_gaaraas      # imported here: the other pages work without Chrome
        from scrapers import scrape_dakar_auto, scrape_gaaraas
        bar = st.progress(0.0, text="Scraping...")
        try:
            scrape, clean = ((scrape_dakar_auto, clean_dakar_auto) if source == "Dakar-Auto"
                             else (scrape_gaaraas, clean_gaaraas))
            raw = scrape(n_pages, progress=lambda p: bar.progress(p, text="Scraping..."))
            if raw.empty:
                st.warning("No advert was found. The website may be slow or its layout may have changed.")
            else:
                cleaned = clean(raw)
                new_rows = save_dataframe(cleaned, TABLES[source])
                bar.empty()
                st.success(f"{len(raw)} adverts scraped, {new_rows} new rows saved in the table '{TABLES[source]}'.")
                show_table(cleaned, f"Cleaned data - {source}")
                st.download_button("Download this cleaned data (CSV)", cleaned.to_csv(index=False).encode("utf-8"),
                                   f"{TABLES[source]}_scraped.csv", "text/csv")
        except Exception as e:
            bar.empty()
            st.error(f"Scraping failed: {e}")

# ---------- 2. Download raw data ----------
elif option == "Download raw scraped data (Web Scraper)":
    st.subheader("Raw data (not cleaned) collected with the Web Scraper extension")
    for source, path in RAW_FILES.items():
        st.markdown(f"#### {source}")
        if os.path.exists(path):
            raw = pd.read_csv(path)
            st.write(f"Data dimension: {raw.shape[0]} rows and {raw.shape[1]} columns.")
            st.dataframe(raw.head(50), use_container_width=True)
            st.download_button(f"Download raw data - {source}", raw.to_csv(index=False).encode("utf-8"),
                               os.path.basename(path), "text/csv", key=source)
        else:
            st.warning(f"File not found: {path}")

# ---------- 3. Dashboard ----------
elif option == "Dashboard of the data":
    source = st.radio("Data source", list(TABLES), horizontal=True)
    df = load_table(TABLES[source])
    if df.empty:
        st.warning("The database is empty. Scrape some data first, or add the cleaned csv files to the data folder.")
        st.stop()
    brands = st.multiselect("Filter by brand (optional)", sorted(df["brand"].dropna().unique()))
    if brands:
        df = df[df["brand"].isin(brands)]

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Adverts", f"{len(df):,}")
    k2.metric("Median price (F CFA)", f"{df['price'].median():,.0f}")
    k3.metric("Median mileage (km)", f"{df['mileage'].median():,.0f}")
    k4.metric("Brands", df["brand"].nunique())

    def bar_counts(ax, series, title, top=10):
        series.value_counts().head(top).sort_values().plot.barh(ax=ax, color="#1f77b4")
        ax.set_title(title)
        ax.set_xlabel("Number of adverts")
        ax.set_ylabel("")

    def line_price_year(ax):
        d = df[df["year"] >= 1995].groupby("year")["price"].median()
        d.plot(ax=ax, marker="o", color="#d62728")
        ax.set_title("Median price by year")
        ax.set_ylabel("Price (F CFA)")

    def scatter(ax):
        d = df.sample(min(len(df), 3000), random_state=1)
        ax.scatter(d["mileage"], d["price"], s=6, alpha=0.4)
        ax.set_title("Price vs mileage")
        ax.set_xlabel("Mileage (km)")
        ax.set_ylabel("Price (F CFA)")
        ax.set_xlim(0, d["mileage"].quantile(0.99))
        ax.set_ylim(0, d["price"].quantile(0.99))

    if source == "Dakar-Auto":
        plots = [lambda ax: bar_counts(ax, df["brand"], "Top 10 brands"), line_price_year,
                 lambda ax: bar_counts(ax, df["fuel_type"], "Fuel type"),
                 lambda ax: bar_counts(ax, df["category"], "Vehicle category"),
                 lambda ax: bar_counts(ax, df["condition"], "Condition"), scatter]
    else:
        plots = [lambda ax: bar_counts(ax, df["brand"], "Top 10 brands"), line_price_year,
                 lambda ax: bar_counts(ax, df["gearbox"], "Gearbox type"),
                 lambda ax: bar_counts(ax, df["region"], "Region of sale"), scatter]
    cols = st.columns(2)
    for i, plot in enumerate(plots):
        fig, ax = plt.subplots(figsize=(6, 3.6))
        plot(ax)
        fig.tight_layout()
        cols[i % 2].pyplot(fig)
        plt.close(fig)
    show_table(df.head(200), "Sample of the data (200 first rows)")

# ---------- 4. Evaluation forms ----------
else:
    st.subheader("Give your feedback")
    st.write("Please evaluate this application. It takes about 5 to 10 minutes.")
    c1, c2 = st.columns(2)
    c1.link_button("Kobo evaluation form", KOBO_FORM_URL, use_container_width=True)
    c2.link_button("Google Forms evaluation", GOOGLE_FORM_URL, use_container_width=True)
