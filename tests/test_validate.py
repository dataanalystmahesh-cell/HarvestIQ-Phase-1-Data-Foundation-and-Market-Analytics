import pandas as pd
import pytest

from pipeline.validate import RULES, validate

GOOD = dict(TXN_NO="GC10000", TXN_DATE="2026-03-01", TYPE="PUR", PARTY_CODE="F1",
            PARTY_NAME="x", MOBILE="", VILLAGE="", VARIETY="Teja", GRADE="A", QTY="10",
            UNIT="Bag", RATE="150", AMOUNT="60000", MARKET="", PAY_DATE="", REMARKS="",
            COLD_STORAGE="", STALK="", source_file="a.csv", source_row=2)


def test_good_row_passes():
    validate(pd.DataFrame([GOOD]))


@pytest.mark.parametrize("column", [c for c in RULES if c != "VILLAGE"])
def test_bad_value_stops_the_run(column):
    bad = "" if column == "PARTY_NAME" else "?"
    with pytest.raises(SystemExit) as stopped:
        validate(pd.DataFrame([{**GOOD, column: bad}]))
    assert column in str(stopped.value)


def test_missing_column_stops_the_run():
    with pytest.raises(SystemExit):
        validate(pd.DataFrame([GOOD]).drop(columns=["RATE"]))
