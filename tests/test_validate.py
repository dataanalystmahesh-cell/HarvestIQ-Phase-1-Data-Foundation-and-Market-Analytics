import pandas as pd
import pytest

from pipeline.validate import RULES, listed_rows, validate

GOOD = dict(TXN_NO="GC10000", TXN_DATE="2026-03-01", TYPE="PUR", PARTY_CODE="F1",
            PARTY_NAME="x", MOBILE="", VILLAGE="", VARIETY="Teja", GRADE="A", QTY="10",
            UNIT="Bag", RATE="150", AMOUNT="60000", MARKET="", PAY_DATE="", REMARKS="",
            COLD_STORAGE="", STALK="", source_file="a.csv", source_row=2)


@pytest.fixture(autouse=True)
def run_in_temp_folder(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # so tests never overwrite the real logs


def test_good_row_passes():
    validate(pd.DataFrame([GOOD]))


def test_duplicate_and_test_rows_are_listed():
    rows = [GOOD, {**GOOD, "source_row": 3},
            {**GOOD, "source_row": 4, "PARTY_NAME": "test"}]
    reasons = list(listed_rows(pd.DataFrame(rows))["reason"])
    assert reasons == ["exact duplicate: set aside",
                       "marked test: kept until the client decides"]


@pytest.mark.parametrize("column", list(RULES))
def test_bad_value_stops_the_run(column):
    bad = {"PARTY_NAME": "", "VILLAGE": "123456"}.get(column, "?")
    with pytest.raises(SystemExit) as stopped:
        validate(pd.DataFrame([{**GOOD, column: bad}]))
    assert column in str(stopped.value)


def test_missing_column_stops_the_run():
    with pytest.raises(SystemExit):
        validate(pd.DataFrame([GOOD]).drop(columns=["RATE"]))
