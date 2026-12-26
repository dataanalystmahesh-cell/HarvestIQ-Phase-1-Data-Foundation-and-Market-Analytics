from pathlib import Path

import pandas as pd
import streamlit as st

st.title("HarvestIQ: first slice")
table = pd.read_csv("data/clean/counts.csv")
a, b, c = st.columns(3)
a.metric("Rows read", int(table["read"].sum()))
b.metric("Loaded", int(table["loaded"].sum()))
c.metric("Set aside", int(table["set_aside"].sum()))
st.dataframe(table, hide_index=True)

summary = Path("data/clean/price_join_summary.csv")
if summary.exists():
    st.subheader("March 2026 ledger rows joined to Guntur APMC prices")
    st.dataframe(pd.read_csv(summary), hide_index=True)
    st.caption("Open question: Teja and 334 use the red varieties' prices. 341 uses Byadgi, else Other.")
    st.subheader("Days without a price")
    st.dataframe(pd.read_csv("data/clean/missing_price_days.csv"), hide_index=True)
