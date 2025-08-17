import sqlite3
import pandas as pd
from pathlib import Path

# Project root (.. from streamlit_app/)
BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "Datasets"   # <-- your real folder name
DB_PATH = BASE_DIR / "food.db"     # file-backed SQLite

def get_conn():
    return sqlite3.connect(DB_PATH, check_same_thread=False)

def table_exists(conn, table_name: str) -> bool:
    q = "SELECT name FROM sqlite_master WHERE type='table' AND name=?;"
    cur = conn.execute(q, (table_name,))
    return cur.fetchone() is not None

def ensure_tables():
    """Ensure all 4 tables exist; if not, create them from CSVs."""
    with get_conn() as conn:
        needed = ["Providers", "Receivers", "Food_Listings", "Claims"]
        exist = {t: table_exists(conn, t) for t in needed}
        if all(exist.values()):
            return  # all good

        # Load CSVs
        prov_csv = DATA_DIR / "providers_data.csv"
        recv_csv = DATA_DIR / "receivers_data.csv"
        food_csv = DATA_DIR / "food_listings_data.csv"
        clms_csv = DATA_DIR / "claims_data.csv"

        # Validate presence
        for p in [prov_csv, recv_csv, food_csv, clms_csv]:
            if not p.exists():
                raise FileNotFoundError(f"Missing CSV: {p}")

        providers = pd.read_csv(prov_csv)
        receivers = pd.read_csv(recv_csv)
        food      = pd.read_csv(food_csv)
        claims    = pd.read_csv(clms_csv)

        # Write to SQLite
        providers.to_sql("Providers", conn, index=False, if_exists="replace")
        receivers.to_sql("Receivers", conn, index=False, if_exists="replace")
        food.to_sql("Food_Listings", conn, index=False, if_exists="replace")
        claims.to_sql("Claims", conn, index=False, if_exists="replace")

def df(sql, params=None):
    with get_conn() as conn:
        return pd.read_sql_query(sql, conn, params=params)

def exec_sql(sql, params=None):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(sql, params or [])
        conn.commit()

# --- CRUD helpers (Food_Listings) ---
def create_listing(food_name, qty, expiry, provider_id, provider_type, location, food_type, meal_type):
    sql = """
    INSERT INTO Food_Listings (Food_Name, Quantity, Expiry_Date, Provider_ID, Provider_Type, Location, Food_Type, Meal_Type)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?);
    """
    exec_sql(sql, [food_name, qty, expiry, provider_id, provider_type, location, food_type, meal_type])

def update_listing(food_id, **fields):
    if not fields:
        return
    sets = ", ".join([f"{k} = ?" for k in fields.keys()])
    params = list(fields.values()) + [food_id]
    sql = f"UPDATE Food_Listings SET {sets} WHERE Food_ID = ?;"
    exec_sql(sql, params)

def delete_listing(food_id):
    exec_sql("DELETE FROM Food_Listings WHERE Food_ID = ?;", [food_id])
