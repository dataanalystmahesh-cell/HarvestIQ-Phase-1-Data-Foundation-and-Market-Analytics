import pandas as pd
import streamlit as st

st.title("Unsold cold storage lots")
lots = pd.read_csv("data/clean/unsold_lots.csv")
priced = lots[lots["price_date"].notna()]

st.caption(f"Latest published Guntur price used: {priced['price_date'].max()}. "
           "An estimate, not a live price. After rent, weight loss and, where shown, interest.")
a, b, c = st.columns(3)
a.metric("Unsold lots", len(lots))
b.metric("With interest: gain or loss", f"₹{priced['gain_with_interest'].sum():,.0f}")
c.metric("Without interest: gain or loss", f"₹{priced['gain_without_interest'].sum():,.0f}")
st.write(f"Totals cover the {len(priced)} lots with a price. "
         f"{len(lots) - len(priced)} lots show no price.")
st.caption("Open assumptions: Teja and 334 use the red varieties' prices; after 9 months only "
           "one season's rent is charged.")

variety = st.selectbox("Variety", ["All", *sorted(lots["variety"].astype(str).unique())])
shown = lots if variety == "All" else lots[lots["variety"].astype(str) == variety]
shown = shown.astype({"price_date": "object"}).fillna({"price_date": "no price"})
st.dataframe(shown, hide_index=True)
