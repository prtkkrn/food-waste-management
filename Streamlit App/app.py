import streamlit as st
import pandas as pd
from pathlib import Path
from data import df, exec_sql, ensure_tables, create_listing, update_listing, delete_listing

st.set_page_config(page_title="Local Food Wastage — MVP", layout="wide")
st.title("🍽️ Local Food Wastage Management — MVP")

# Ensure DB tables exist (seed from CSVs if missing)
ensure_tables()

# KPI row
kpi_col1, kpi_col2, kpi_col3 = st.columns(3)
with kpi_col1:
    total_qty = df("SELECT SUM(Quantity) AS qty FROM Food_Listings;")["qty"].iat[0]
    st.metric("Total Available Quantity", int(total_qty or 0))
with kpi_col2:
    cmix = df("SELECT Status, COUNT(*) cnt FROM Claims GROUP BY Status;")
    comp = int(cmix.loc[cmix["Status"]=="Completed","cnt"].sum())
    tot  = int(cmix["cnt"].sum())
    rate = round(100*comp/tot,2) if tot else 0
    st.metric("Completion Rate (%)", rate)
with kpi_col3:
    top_city = df("""
    SELECT Location AS City, COUNT(*) n FROM Food_Listings
    GROUP BY Location ORDER BY n DESC, City ASC LIMIT 1;
    """)
    st.metric("Top City by Listings", top_city["City"].iat[0] if len(top_city) else "—")

st.divider()

# Sidebar Filters
with st.sidebar:
    st.header("Filters")
    cities = df("SELECT DISTINCT Location AS City FROM Food_Listings ORDER BY City;")["City"].tolist()
    f_city = st.selectbox("City", ["(All)"] + cities)

    f_type = st.selectbox("Food Type", ["(All)"] + df("SELECT DISTINCT Food_Type FROM Food_Listings ORDER BY 1;")["Food_Type"].tolist())
    m_type = st.selectbox("Meal Type", ["(All)"] + df("SELECT DISTINCT Meal_Type FROM Food_Listings ORDER BY 1;")["Meal_Type"].tolist())
    status = st.selectbox("Claim Status", ["(All)","Completed","Pending","Cancelled"])

# Listings table
st.subheader("📦 Available Listings")
where = []
params = []
if f_city != "(All)":
    where.append("Location = ?"); params.append(f_city)
if f_type != "(All)":
    where.append("Food_Type = ?"); params.append(f_type)
if m_type != "(All)":
    where.append("Meal_Type = ?"); params.append(m_type)
w = ("WHERE " + " AND ".join(where)) if where else ""
listings = df(f"SELECT * FROM Food_Listings {w} ORDER BY date(Expiry_Date) ASC;", params)
st.dataframe(listings, use_container_width=True, height=350)

# Claims table (optional status filter)
st.subheader("🧾 Claims")
w2, p2 = ("", [])
if status != "(All)":
    w2, p2 = ("WHERE Status = ?", [status])
claims = df(f"""
SELECT c.Claim_ID, c.Status, c.Timestamp, f.Food_Name, f.Location, r.Name AS Receiver
FROM Claims c
JOIN Food_Listings f ON f.Food_ID = c.Food_ID
JOIN Receivers r ON r.Receiver_ID = c.Receiver_ID
{w2}
ORDER BY c.Timestamp DESC
""", p2)
st.dataframe(claims, use_container_width=True, height=300)

st.divider()

# --- CRUD: Create / Update / Delete listing ---
st.subheader("✍️ Manage Listings (CRUD)")

with st.expander("Create new listing"):
    col1, col2, col3 = st.columns(3)
    with col1:
        food_name = st.text_input("Food Name")
        qty = st.number_input("Quantity", min_value=0, step=1)
        expiry = st.date_input("Expiry Date")
    with col2:
        provider_id = st.number_input("Provider_ID", min_value=0, step=1)
        provider_type = st.selectbox("Provider Type", ["Restaurant","Grocery Store","Supermarket","Catering Service"])
    with col3:
        location = st.text_input("Location (City)")
        food_type = st.selectbox("Food Type", ["Vegetarian","Non-Vegetarian","Vegan"])
        meal_type = st.selectbox("Meal Type", ["Breakfast","Lunch","Dinner","Snacks"])
    if st.button("Create Listing"):
        create_listing(food_name, int(qty), str(expiry), int(provider_id), provider_type, location, food_type, meal_type)
        st.success("Listing created.")

with st.expander("Update listing"):
    target_id = st.number_input("Food_ID to update", min_value=0, step=1, key="upd_id")
    new_qty   = st.number_input("New Quantity", min_value=0, step=1, key="upd_qty")
    if st.button("Update Quantity"):
        update_listing(int(target_id), Quantity=int(new_qty))
        st.success("Listing updated.")

with st.expander("Delete listing"):
    del_id = st.number_input("Food_ID to delete", min_value=0, step=1, key="del_id")
    if st.button("Delete"):
        delete_listing(int(del_id))
        st.warning("Listing deleted.")
