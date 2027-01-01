"""Match stored sales to lots and value what is still in cold storage.

Rules: BRD rules 3 to 5 and the decision log (D26, D29, D38, D40, D45, D46).
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.prices import daily_prices, read_prices  # noqa: E402

PRICES = Path("data/raw/guntur_prices_2026-11_12_downloaded_2026-12-31.csv")
CLEAN = Path("data/clean")
RENT_PER_BAG = 180     # one season only (D26)
BAG_QTL = 0.4
LOSS_PER_MONTH = 0.01  # of original weight, months counted as days / 30
INTEREST = 0.12
GRADE_PRICE = {"Best": "market_max", "Medium": "market_modal", "Tallu": "market_min"}


def months_between(start, end):
    return max((end - start).days, 0) / 30


def match(stored):
    """Return (lots with remaining original quantity, unmatched sold quintals)."""
    order = ["txn_date", "source_file", "source_row"]
    lots = stored[stored["type"] == "Purchase"].sort_values(order).copy()
    lots["storage"] = lots["COLD_STORAGE"].fillna("")
    lots["remaining_qtl"] = lots["quantity_qtl"].astype(float)
    unmatched = 0.0
    for sale in stored[stored["type"] == "Sale"].sort_values(order).itertuples():
        wanted = float(sale.quantity_qtl)
        usable = ((lots["variety"] == sale.variety) & (lots["txn_date"] <= sale.txn_date)
                  & (lots["remaining_qtl"] > 1e-9))
        if sale.COLD_STORAGE:  # a named storage only takes lots in that storage (D38)
            usable &= lots["storage"] == sale.COLD_STORAGE
        for i in lots.index[usable]:
            # weight already lost means the sale uses up more original weight (D46)
            left = max(1 - LOSS_PER_MONTH * months_between(lots.at[i, "txn_date"], sale.txn_date),
                       0.01)
            taken = min(wanted, lots.at[i, "remaining_qtl"] * left)
            lots.at[i, "remaining_qtl"] -= taken / left
            wanted -= taken
            if wanted <= 1e-9:
                break
        unmatched += max(wanted, 0)
    return lots, unmatched


def value(lots, daily):
    """One row per unsold lot, valued at the latest price for its price group."""
    latest = daily.sort_values("date").groupby("price_group").tail(1).set_index("price_group")
    as_at = daily["date"].max()
    rows = []
    for lot in lots[lots["remaining_qtl"] > 0.005].itertuples():
        group = "341" if lot.variety == "341" else "red"
        price = latest.loc[group] if group in latest.index else None
        day = price["date"] if price is not None else as_at
        qty = lot.remaining_qtl
        months = months_between(lot.txn_date, day)
        weight = qty * max(1 - LOSS_PER_MONTH * months, 0)
        buying = qty * lot.rate_per_qtl
        rent = qty / BAG_QTL * RENT_PER_BAG
        paid = lot.pay_date
        interest = 0.0 if pd.isna(paid) else buying * INTEREST * max((day - paid).days, 0) / 365

        row = {"lot": f"{lot.source_file} row {lot.source_row}", "txn_no": lot.TXN_NO,
               "bought_on": lot.txn_date.date(), "variety": lot.variety, "grade": lot.grade,
               "stalk": lot.stalk, "storage": lot.storage or "storage not recorded",
               "unsold_qtl": round(qty, 2), "weight_today_qtl": round(weight, 2),
               "buying_value": round(buying), "rent": round(rent),
               "weight_loss_value": None, "interest": round(interest),
               "price_date": None, "price_per_qtl": None,
               "fetch_with_interest": None, "fetch_without_interest": None,
               "gain_with_interest": None, "gain_without_interest": None,
               "over_9_months": months > 9, "unpaid_no_interest": pd.isna(paid)}
        if price is not None:
            rate = price[GRADE_PRICE[lot.grade]] * (1.08 if lot.stalk == "Stemless" else 1)
            gross = weight * rate  # weight loss is already taken off the weight
            row.update(price_date=day.date(), price_per_qtl=round(rate),
                       weight_loss_value=round((qty - weight) * rate),
                       fetch_with_interest=round(gross - rent - interest),
                       fetch_without_interest=round(gross - rent),
                       gain_with_interest=round(gross - rent - interest - buying),
                       gain_without_interest=round(gross - rent - buying))
        rows.append(row)
    return pd.DataFrame(rows)


def main():
    transactions = pd.read_parquet(CLEAN / "transactions.parquet")
    transactions["COLD_STORAGE"] = transactions["COLD_STORAGE"].fillna("")
    stored = transactions[transactions["stored"]]
    lots, unmatched = match(stored)
    result = value(lots, daily_prices(read_prices(pd.read_csv(PRICES))))
    result.to_csv(CLEAN / "unsold_lots.csv", index=False)
    priced = result["price_date"].notna()
    print(f"Lots: {len(lots)}, unsold: {len(result)}, unsold qtl: {result['unsold_qtl'].sum():,.0f}")
    print(f"Priced: {int(priced.sum())}, no price: {int((~priced).sum())}")
    print(f"Stored sales with no matching lot: {unmatched:,.0f} qtl")
    print(f"Over 9 months: {int(result['over_9_months'].sum())}")


if __name__ == "__main__":
    main()
