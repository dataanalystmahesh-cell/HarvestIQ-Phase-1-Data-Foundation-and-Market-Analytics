import pandas as pd
import pytest

from pipeline.lots import match, value


def row(**changes):
    base = dict(source_file="a.csv", source_row=2, TXN_NO="T1", type="Purchase",
                txn_date=pd.Timestamp("2026-01-01"), pay_date=pd.Timestamp("2026-01-01"),
                variety="Teja", grade="Medium", stalk="With stalk", quantity_qtl=40.0,
                rate_per_qtl=15000.0, COLD_STORAGE="CS-2")
    base.update(changes)
    return base


def test_lot_worked_by_hand():
    # 180 days = 6 months: 6% loss, 37.6 qtl left
    lots, _ = match(pd.DataFrame([row()]))
    daily = pd.DataFrame([dict(date=pd.Timestamp("2026-06-30"), price_group="red",
                               market_min=1, market_modal=17000, market_max=1)])
    lot = value(lots, daily).iloc[0]
    interest = 600000 * 0.12 * 180 / 365
    assert lot["weight_today_qtl"] == pytest.approx(37.6)
    assert lot["rent"] == 18000
    assert lot["gain_without_interest"] == 37.6 * 17000 - 18000 - 600000
    assert lot["fetch_with_interest"] == round(37.6 * 17000 - 18000 - interest)


def test_oldest_lot_in_the_named_storage_is_used_first():
    rows = [row(), row(source_row=3, txn_date=pd.Timestamp("2026-02-01")),
            row(source_row=4, COLD_STORAGE="Sri Venkateswara CS"),
            row(source_row=5, type="Sale", quantity_qtl=10.0)]
    lots, unmatched = match(pd.DataFrame(rows))
    left = dict(zip(lots["source_row"], lots["remaining_qtl"]))
    assert left[2] == pytest.approx(30) and left[3] == 40 and left[4] == 40
    assert unmatched == 0


def test_341_without_a_price_shows_no_price():
    lots, _ = match(pd.DataFrame([row(variety="341")]))
    daily = pd.DataFrame([dict(date=pd.Timestamp("2026-06-30"), price_group="red",
                               market_min=1, market_modal=2, market_max=3)])
    assert pd.isna(value(lots, daily).iloc[0]["price_date"])
