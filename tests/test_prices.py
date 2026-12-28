import pandas as pd
import pytest

from pipeline.prices import daily_prices, join, read_prices


def price(**changes):
    base = dict(Arrival_Date="02/03/2026", Commodity="Dry Chillies", Market="Guntur APMC",
                Variety="Red", Grade="FAQ", Min_Price=100, Modal_Price=200, Max_Price=300)
    base.update(changes)
    return base


def test_white_is_left_out():
    rows = [price(), price(Variety="White", Min_Price=10)]
    day = daily_prices(read_prices(pd.DataFrame(rows))).iloc[0]
    assert day["market_min"] == 100


def test_join_marks_how_each_row_was_priced():
    daily = daily_prices(read_prices(pd.DataFrame([price()])))
    dates = pd.to_datetime(["2026-03-01", "2026-03-02", "2026-03-03"])
    out = join(pd.DataFrame({"txn_date": dates, "variety": "Teja"}), daily)
    assert list(out["price_status"]) == ["no price", "same day", "previous day"]


def test_bad_price_order_stops_the_run():
    with pytest.raises(SystemExit):
        read_prices(pd.DataFrame([price(Min_Price=500)]))


def test_341_uses_byadgi_then_other():
    rows = [price(), price(Variety="Other", Modal_Price=150),
            price(Variety="Byadgi", Modal_Price=250),
            price(Arrival_Date="03/03/2026", Variety="Other", Modal_Price=160)]
    daily = daily_prices(read_prices(pd.DataFrame(rows)))
    assert list(daily[daily["price_group"] == "341"]["market_modal"]) == [250, 160]
