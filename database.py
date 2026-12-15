"""SQLite database: one table per data source (dakar_auto, gaaraas)."""
import os
import sqlite3
import pandas as pd
from cleaning import DAKAR_COLUMNS, GAARAAS_COLUMNS

DB_PATH = "data/cars.db"
# table -> (cleaned csv created by the notebook, names of the raw columns)
SOURCES = {"dakar_auto": ("data/dakar_auto_clean.csv", DAKAR_COLUMNS),
           "gaaraas": ("data/gaaraas_clean.csv", GAARAAS_COLUMNS)}


def connect():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    return sqlite3.connect(DB_PATH)


def count_rows(table):
    with connect() as conn:
        try:
            return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        except sqlite3.OperationalError:
            return 0


def init_db():
    """Fill an empty table from the cleaned csv of the notebook (if data/cars.db was not committed)."""
    conn = connect()
    for table, (csv_path, names) in SOURCES.items():
        if count_rows(table) == 0 and os.path.exists(csv_path):
            pd.read_csv(csv_path).rename(columns=names).to_sql(table, conn, if_exists="replace", index=False)
    conn.commit()
    conn.close()


def save_dataframe(df, table):
    """Add cleaned rows to a table, then delete the duplicated rows. Returns the number of new rows."""
    before = count_rows(table)
    conn = connect()
    df.to_sql(table, conn, if_exists="append", index=False)
    cols = ", ".join(f'"{c}"' for c in df.columns)
    conn.execute(f"DELETE FROM {table} WHERE rowid NOT IN (SELECT MIN(rowid) FROM {table} GROUP BY {cols})")
    conn.commit()
    conn.close()
    return count_rows(table) - before


def load_table(table):
    with connect() as conn:
        try:
            return pd.read_sql(f"SELECT * FROM {table}", conn)
        except Exception:
            return pd.DataFrame()
