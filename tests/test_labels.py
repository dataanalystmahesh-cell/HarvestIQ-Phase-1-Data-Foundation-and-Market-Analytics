import pandas as pd

from pipeline.labels import label_rows


def row(**changes):
    base = dict(TXN_NO="T1", TXN_DATE="2026-03-01", TYPE="Purchase", PARTY_NAME="x",
                PARTY_CODE="F1", MOBILE="", VARIETY="Teja", GRADE="Best", STALK="With stalk",
                QTY="10", UNIT="Qtl", RATE="15000", AMOUNT="150000", PAY_DATE="",
                COLD_STORAGE="", REMARKS="", MARKET="", VILLAGE="",
                source_file="a.csv", source_row=2)
    base.update(changes)
    return base


def test_every_row_gets_one_label():
    raw = pd.DataFrame([row(), row(source_row=3), row(source_row=4, TXN_NO="T2", TYPE="PUR")])
    out = label_rows(raw)
    assert list(out["status"]) == ["loaded", "set aside", "loaded with correction"]
    assert out["detail"].iloc[1] == "exact duplicate of a.csv row 2"
    assert "TYPE PUR read as Purchase" in out["detail"].iloc[2]
