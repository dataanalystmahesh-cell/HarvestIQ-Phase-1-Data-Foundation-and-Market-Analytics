"""Join one month of Guntur APMC dry chilli prices to the loaded ledger rows."""
import sys
from pathlib import Path

import pandas as pd

PRICES = Path("data/raw/guntur_prices_2026-03_downloaded_2026-12-26.csv")
CLEAN = Path("data/clean")
MONTH = "2026-03"

# Teja and 334: the four red varieties together (open question, D40). White is left out.
# 341: the "Byadgi" price where published, otherwise "Other" (client rule).
RED_VARIETIES = ["Guntur", "Red", "Red New", "Red Top"]


def read_prices(df):
    """Check the public rows. A failed check stops the run."""
    needed = {"Arrival_Date", "Commodity", "Market", "Variety", "Grade",
              "Min_Price", "Modal_Price", "Max_Price"}
    if needed - set(df.columns):
        sys.exit(f"Stopped: missing columns {sorted(needed - set(df.columns))}")
    df = df.copy()
    if set(df["Market"]) != {"Guntur APMC"} or set(df["Commodity"]) != {"Dry Chillies"}:
        sys.exit("Stopped: expected only Dry Chillies at Guntur APMC")
    df["date"] = pd.to_datetime(df["Arrival_Date"], format="%d/%m/%Y")
    for column in ["Min_Price", "Modal_Price", "Max_Price"]:
        df[column] = pd.to_numeric(df[column])
    ordered = (df["Min_Price"] > 0) & (df["Min_Price"] <= df["Modal_Price"]) \
        & (df["Modal_Price"] <= df["Max_Price"])
    if not ordered.all():
        sys.exit("Stopped: prices must be positive with min <= modal <= max")
    if df.duplicated(["date", "Variety", "Grade"]).any():
        sys.exit("Stopped: more than one row for a date, variety and grade")
    return df


def _summarise(rows):
    return (rows.groupby("date", as_index=False)
            .agg(market_min=("Min_Price", "min"), market_modal=("Modal_Price", "median"),
                 market_max=("Max_Price", "max")))


def daily_prices(df):
    """One price row per price group and trading day."""
    red = _summarise(df[df["Variety"].isin(RED_VARIETIES)]).assign(price_group="red")
    byadgi = _summarise(df[df["Variety"] == "Byadgi"])
    other = _summarise(df[df["Variety"] == "Other"])
    other = other[~other["date"].isin(byadgi["date"])]
    frames = [f.assign(price_group="341") for f in (byadgi, other) if len(f)]
    return pd.concat([red, *frames], ignore_index=True).sort_values("date")


def join(transactions, daily):
    """Same day's price, else the previous trading day's (marked), else blank."""
    group = transactions["variety"].map({"Teja": "red", "334": "red", "341": "341"})
    left = transactions.assign(price_group=group).sort_values("txn_date")
    left = left.astype({"txn_date": "datetime64[ns]", "price_group": "object"})
    right = daily.astype({"date": "datetime64[ns]", "price_group": "object"})
    right = right.rename(columns={"date": "price_date"})
    out = pd.merge_asof(left, right, left_on="txn_date", right_on="price_date",
                        by="price_group", direction="backward")
    out["price_status"] = "previous day"
    out.loc[out["price_date"] == out["txn_date"], "price_status"] = "same day"
    out.loc[out["price_date"].isna(), "price_status"] = "no price"
    return out


def main():
    daily = daily_prices(read_prices(pd.read_csv(PRICES)))
    transactions = pd.read_parquet(CLEAN / "transactions.parquet")
    month = transactions[transactions["txn_date"].dt.strftime("%Y-%m") == MONTH]
    joined = join(month, daily)
    if len(joined) != len(month):
        sys.exit("Stopped: the join changed the row count")

    start = pd.Timestamp(MONTH + "-01")
    days = pd.date_range(start, start + pd.offsets.MonthEnd(0))
    missing = days.difference(pd.DatetimeIndex(daily["date"].unique()))
    summary = joined["price_status"].value_counts()

    joined.to_parquet(CLEAN / "march_with_prices.parquet", index=False)
    pd.DataFrame({"date": missing.strftime("%Y-%m-%d"), "weekday": missing.day_name()}) \
        .to_csv(CLEAN / "missing_price_days.csv", index=False)
    summary.rename_axis("price_status").to_csv(CLEAN / "price_join_summary.csv")
    print(f"Ledger rows in {MONTH}: {len(month)}, trading days with a price: {daily['date'].nunique()}")
    print(summary.to_string())
    print(f"Calendar days without a price: {len(missing)}")


if __name__ == "__main__":
    main()
