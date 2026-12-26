import pandas as pd
import streamlit as st

st.title("HarvestIQ: first slice")
table = pd.read_csv("data/clean/counts.csv")
a, b, c = st.columns(3)
a.metric("Rows read", int(table["read"].sum()))
b.metric("Loaded", int(table["loaded"].sum()))
c.metric("Set aside", int(table["set_aside"].sum()))
st.dataframe(table, hide_index=True)
