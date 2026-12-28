import pandas as pd
import pytest

from pipeline.ingest import clean, counts


def row(**changes):
    base = dict(TXN_NO="T1", TXN_DATE="2026-03-01", TYPE="PUR", PARTY_NAME="x", PARTY_CODE="",
                MOBILE="", VARIETY="S17", GRADE="A", STALK="", QTY="10", UNIT="Bag",
                RATE="150", AMOUNT="60000", PAY_DATE="", COLD_STORAGE="CS-2", REMARKS="",
                MARKET="", VILLAGE="", source_file="a.csv", source_row=2)
    base.update(changes)
    return base


def test_conversion_and_privacy():
    loaded, _ = clean(pd.DataFrame([row()]))
    first = loaded.iloc[0]
    assert first["quantity_qtl"] == 4
    assert first["rate_per_qtl"] == 15000
    assert first["amount"] == 60000
    assert first["party_code"] == "TMP0001"
    assert not {"PARTY_NAME", "MOBILE"} & set(loaded.columns)


def test_duplicate_is_set_aside_and_counts_reconcile():
    raw = pd.DataFrame([row(), row(source_row=3)])
    loaded, set_aside = clean(raw)
    assert (len(loaded), len(set_aside)) == (1, 1)
    assert counts(raw, loaded, set_aside)["read"].sum() == 2


def test_unknown_value_stops_the_run():
    with pytest.raises(SystemExit):
        clean(pd.DataFrame([row(TYPE="Gift")]))
