import csv
import os
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

# ---------- Settings: paste your two form links here ----------
KOBO_FORM_URL = "https://ee.kobotoolbox.org/x/KzWYnxLh"
GOOGLE_FORM_URL = "https://docs.google.com/forms/d/e/1FAIpQLSefaxKTjuI9O5PrODr_vW4zLJTpS0v-V2EtjdKZellk0Q6b3g/viewform"

RAW_FILES = {  # raw data exported from the Web Scraper extension (no cleaning)
    "Dakar-Auto": "dakar_cars.csv",
    "Gaaraas": "gaaraas_cars.csv",
}
CLEAN_FILES = {  # cleaned data collected with Selenium
    "Dakar-Auto": "selenium_dakar_cars.csv",
    "Gaaraas": "selenium_gaaraas_carse.csv",
}
# readable column names (V1, V2... in the csv files)
DAKAR_NAMES = ["brand", "model", "year", "condition", "price", "mileage", "gearbox",
               "fuel_type", "owner", "image_url", "category"]
GAARAAS_NAMES = ["brand", "model", "year", "price", "mileage", "gearbox", "region"]

st.set_page_config(page_title="Cars Data App", page_icon="🚗", layout="wide")
st.markdown("""
<style>
  [data-testid="stSidebar"] {background-color: #1f3b57;}
  [data-testid="stSidebar"] * {color: #ffffff !important;}
  .block-container {padding-top: 2rem;}
</style>""", unsafe_allow_html=True)

# ---------- Sidebar ----------
st.sidebar.header("User Input Features")
option = st.sidebar.selectbox("Options", [
    "Download raw scraped data (Web Scraper)",
    "Download cleaned data (Selenium)",
    "Dashboard of the data",
    "Evaluate the App",
])

st.title("🚗 Cars Data App")
st.write("This app presents car listings from **Dakar-Auto** and **Gaaraas**: "
         "download the raw and cleaned data, explore a dashboard and evaluate the app.")
st.caption("Python libraries: pandas, matplotlib, streamlit  |  "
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


# ---------- 1. Download raw data ----------
if option == "Download raw scraped data (Web Scraper)":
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
