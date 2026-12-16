import csv
import os
import matplotlib.pyplot as plt
import pandas as pd
import requests
import streamlit as st
from bs4 import BeautifulSoup

# ---------- Settings: paste your two form links here ----------
KOBO_FORM_URL = "https://ee.kobotoolbox.org/x/KzWYnxLh"
GOOGLE_FORM_URL = "https://docs.google.com/forms/d/e/1FAIpQLSefaxKTjuI9O5PrODr_vW4zLJTpS0v-V2EtjdKZellk0Q6b3g/viewform"

RAW_FILES = {  # raw data exported from the Web Scraper extension (no cleaning)
    "Dakar-Auto": "dakar_cars.csv",
    "Gaaraas": "gaaraas_cars.csv",
}
CLEAN_FILES = {  # cleaned data collected with Selenium
    "Dakar-Auto": "sel_dak_cars.csv",
    "Gaaraas": "selenium_gaaraas_carse.csv",
}
# readable column names (V1, V2... in the csv files)
DAKAR_NAMES = ["brand", "model", "year", "condition", "price", "mileage", "gearbox",
               "fuel_type", "owner", "image_url", "category"]
GAARAAS_NAMES = ["brand", "model", "year", "price", "mileage", "gearbox", "region"]

st.set_page_config(page_title="Cars Data App", page_icon="🚗", layout="wide")
st.markdown("""
<style>
  [data-testid="stSidebar"] {background-color: #d9eeeb;}
  [data-testid="stSidebar"] :is(h2, label, p) {color: #1f3b57;}
  .block-container {padding-top: 2rem;}
</style>""", unsafe_allow_html=True)

# ---------- Sidebar ----------
st.sidebar.header("User Input Features")
n_pages = st.sidebar.selectbox("Number of pages to scrape", [1, 2, 3, 5, 10], index=1)
option = st.sidebar.selectbox("Options", [
    "Scrape data (BeautifulSoup)",
    "Download raw scraped data (Web Scraper)",
    "Download cleaned data (Selenium)",
    "Dashboard of the data",
    "Evaluate the App",
])

st.title("🚗 Cars Data App")
st.write("This app presents car listings from **Dakar-Auto** and **Gaaraas**: "
         "download the raw and cleaned data, explore a dashboard and evaluate the app.")
st.caption("Python libraries: requests, beautifulsoup4, pandas, matplotlib, streamlit  |  "
           "Sources: [Dakar-Auto](https://dakar-auto.com/senegal/voitures-4?&page=1) · "
           "[Gaaraas](https://www.gaaraas.com/fr/users/dakar-auto?page=1)")
st.divider()


def read_raw(path):
    """Read a Web Scraper export without cleaning its values."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        if not f.readline().strip().endswith(";"):
            return pd.read_csv(path)
        f.seek(0)
        # each line is wrapped in quotes and ends with ";": remove this wrapper first
        lines = [row[0] for row in csv.reader(f, delimiter=";") if row]
    rows = [next(csv.reader([line])) for line in lines]
    return pd.DataFrame(rows[1:], columns=rows[0])


def show_table(df, title):
    st.subheader(title)
    st.write(f"Data dimension: {df.shape[0]} rows and {df.shape[1]} columns.")
    st.dataframe(df, width="stretch")


def load_clean(path):
    df = pd.read_csv(path)
    names = DAKAR_NAMES if df.shape[1] == len(DAKAR_NAMES) else GAARAAS_NAMES
    df.columns = names
    return df


def text_of(box, selector):
    found = box.select_one(selector)
    return " ".join(found.get_text(" ").split()) if found else None


def parse_dakar(box):
    words = text_of(box, ".listing-card__header__title").split()
    year = words[-1] if words[-1].isdigit() else None
    category = box.select_one(".listing-card__header__category")
    condition = text_of(category, "small")
    attrs = [" ".join(a.get_text(" ").split()) for a in box.select(".listing-card__attribute")]
    attrs += [None] * (4 - len(attrs))
    owner = text_of(box, ".time-author")
    image = box.select_one(".listing-card__aside img")
    values = [words[0], " ".join(words[1:-1] if year else words[1:]), year, condition,
              text_of(box, ".listing-card__header__price"), attrs[1], attrs[2], attrs[3],
              owner.replace("Par ", "", 1) if owner else None,
              image.get("src") if image else None,
              " ".join(category.get_text(" ").replace(condition or "", "").split())]
    return dict(zip(DAKAR_NAMES, values))


def parse_gaaraas(box):
    parts = text_of(box, ".specification-section").split()
    engine = box.select_one(".ad-vehicle-engine")
    lines = engine.get_text("\n", strip=True).split("\n") if engine else []
    values = [parts[1], " ".join(parts[2:]), parts[0],
              text_of(box, ".ad-vehicle-price .value"),
              text_of(box, ".ad-vehicle-mileage .value"),
              lines[-1] if lines else None,
              text_of(box, ".location")]
    return dict(zip(GAARAAS_NAMES, values))


SCRAPERS = {  # source: (page address, advert selector, function reading one advert)
    "Dakar-Auto": ("https://dakar-auto.com/senegal/voitures-4?&page={}",
                   "div.listings-cards__list-item", parse_dakar),
    "Gaaraas": ("https://www.gaaraas.com/fr/users/dakar-auto?page={}",
                ".common-ad-card", parse_gaaraas),
}


def scrape(source, pages, bar):
    url, selector, parse = SCRAPERS[source]
    rows = []
    for page in range(1, pages + 1):
        response = requests.get(url.format(page), headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
        response.raise_for_status()
        boxes = BeautifulSoup(response.text, "html.parser").select(selector)
        if not boxes:
            break
        for box in boxes:
            try:
                rows.append(parse(box))
            except (AttributeError, IndexError):
                continue  # skip an incomplete advert
        bar.progress(page / pages, text="Scraping...")
    return pd.DataFrame(rows)


# ---------- Scrape ----------
if option == "Scrape data (BeautifulSoup)":
    source = st.radio("Data source", list(SCRAPERS), horizontal=True)
    if st.button(f"Scrape {n_pages} page(s) of {source}"):
        bar = st.progress(0.0, text="Scraping...")
        try:
            data = scrape(source, n_pages, bar)
            if data.empty:
                st.warning("No advert was found. The website layout may be different.")
            else:
                show_table(data, f"Scraped data - {source}")
                st.download_button("Download this data (CSV)", data.to_csv(index=False).encode("utf-8"),
                                   f"{source}_scraped.csv", "text/csv")
        except requests.RequestException as e:
            st.error(f"Scraping failed: {e}")
        bar.empty()

# ---------- 1. Download raw data ----------
elif option == "Download raw scraped data (Web Scraper)":
    st.subheader("Raw data (not cleaned) collected with the Web Scraper extension")
    for source, path in RAW_FILES.items():
        st.markdown(f"#### {source}")
        if os.path.exists(path):
            raw = read_raw(path)
            st.write(f"Data dimension: {raw.shape[0]} rows and {raw.shape[1]} columns.")
            st.dataframe(raw.head(50), width="stretch")
            st.download_button(f"Download raw data - {source}", raw.to_csv(index=False).encode("utf-8"),
                               os.path.basename(path), "text/csv", key=source)
        else:
            st.warning(f"File not found: {path}")

# ---------- 2. Download cleaned data ----------
elif option == "Download cleaned data (Selenium)":
    for source, path in CLEAN_FILES.items():
        df = load_clean(path)
        show_table(df, source)
        st.download_button(f"Download cleaned data - {source}", df.to_csv(index=False).encode("utf-8"),
                           path, "text/csv", key=source)

# ---------- 3. Dashboard ----------
elif option == "Dashboard of the data":
    source = st.radio("Data source", list(CLEAN_FILES), horizontal=True)
    df = load_clean(CLEAN_FILES[source])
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

    plots = [lambda ax: bar_counts(ax, df["brand"], "Top 10 brands"), line_price_year]
    for column, title in [("gearbox", "Gearbox type"), ("fuel_type", "Fuel type"),
                          ("category", "Vehicle category"), ("condition", "Condition"),
                          ("region", "Region of sale")]:
        if column in df:
            plots.append(lambda ax, c=column, t=title: bar_counts(ax, df[c], t))
    plots.append(scatter)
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
    c1.link_button("Kobo evaluation form", KOBO_FORM_URL, width="stretch")
    c2.link_button("Google Forms evaluation", GOOGLE_FORM_URL, width="stretch")
