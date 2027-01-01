"""Load the twelve ledger files and reconcile every row. Raw files are never changed."""
import hashlib
import io
import sys
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

ZIP = Path("data/raw/SLCT_ledger_Dec25_Nov26.zip")
OUT = Path("data/clean")
LOG = Path("logs/load_log.md")
PERSONAL = ["PARTY_NAME", "MOBILE"]

TYPES = {"Purchase": "Purchase", "PUR": "Purchase", "Kharidu": "Purchase",
         "Sale": "Sale", "SALE": "Sale", "Ammakam": "Sale"}
VARIETIES = {"Teja": "Teja", "TEJA": "Teja", "S17": "Teja", "Teja (S17)": "Teja",
             "334": "334", "S4": "334", "Sannam": "334", "Sannam 334": "334", "Kaddi": "334",
             "341": "341", "341 Byadgi": "341", "Byadgi type": "341"}
GRADES = {"Best": "Best", "A": "Best", "Super": "Best", "Fancy": "Best",
          "Medium": "Medium", "B": "Medium", "Avg": "Medium",
          "Tallu": "Tallu", "Seconds": "Tallu", "C": "Tallu", "Discoloured": "Tallu"}
STALKS = {"With stalk": "With stalk", "with": "With stalk",
          "Stemless": "Stemless", "SL": "Stemless", "": "Stemless"}
KG = {"Bag": 40, "Qtl": 100, "Kg": 1}
STORAGES = {"CS-2", "Sri Venkateswara CS"}
DATE_FORMATS = ["%Y-%m-%d", "%d-%m-%Y", "%d/%m/%y", "%d/%m/%Y",
                "%d-%b-%Y", "%d-%b-%y", "%d.%m.%Y"]


def parse_date(text):
    for fmt in DATE_FORMATS:
        try:
            return pd.to_datetime(text, format=fmt)
        except ValueError:
            pass
    return pd.NaT


def map_values(column, mapping):
    unknown = sorted(set(column) - set(mapping))
    if unknown:
        sys.exit(f"Stopped: unknown values in {column.name}: {unknown}")
    return column.map(mapping)


def read_zip(path):
    frames = []
    with zipfile.ZipFile(path) as z:
        for name in sorted(n for n in z.namelist() if n.lower().endswith(".csv")):
            df = pd.read_csv(io.BytesIO(z.read(name)), dtype=str,
                             keep_default_na=False, encoding="utf-8-sig")
            df["source_file"] = Path(name).name
            df["source_row"] = df.index + 2
            frames.append(df)
    if len(frames) != 12:
        sys.exit(f"Stopped: expected 12 files, found {len(frames)}")
    return pd.concat(frames, ignore_index=True)


def clean(raw):
    """Return (loaded rows, set-aside rows). Names and phone numbers are dropped."""
    source_columns = [c for c in raw.columns if c not in ("source_file", "source_row")]
    duplicate = raw.duplicated(source_columns)
    set_aside = raw.loc[duplicate, ["source_file", "source_row", "TXN_NO"]].copy()
    set_aside["reason"] = "exact duplicate"
    df = raw.loc[~duplicate].copy()

    name = df["PARTY_NAME"].str.lower()
    df["flag_test"] = name.str.contains("test")
    df["flag_one_bag"] = name.str.contains("dummy|demo|trial|sample")
    df["type"] = map_values(df["TYPE"], TYPES)
    df["variety"] = map_values(df["VARIETY"], VARIETIES)
    df["grade"] = map_values(df["GRADE"], GRADES)
    df["stalk"] = map_values(df["STALK"], STALKS)
    df["flag_blank_stalk"] = df["STALK"] == ""

    qty = pd.to_numeric(df["QTY"], errors="coerce")
    rate = pd.to_numeric(df["RATE"], errors="coerce")
    file_amount = pd.to_numeric(df["AMOUNT"], errors="coerce")
    if not ((qty > 0) & (rate > 0) & file_amount.notna()).all():
        sys.exit("Stopped: QTY, RATE or AMOUNT is missing or not positive")
    df["quantity_qtl"] = qty * map_values(df["UNIT"], KG) / 100
    df["quantity_unit"] = "Qtl"
    df["rate_per_qtl"] = rate.where(rate >= 1000, rate * 100)
    df["amount"] = (df["quantity_qtl"] * df["rate_per_qtl"]).round(2)
    df["file_amount"] = file_amount
    df["flag_amount_differs"] = (file_amount / df["amount"] - 1).abs() > 0.01

    df["txn_date"] = df["TXN_DATE"].map(parse_date)
    if df["txn_date"].isna().any():
        sys.exit("Stopped: a transaction date could not be read")
    df["pay_date"] = pd.to_datetime(df["PAY_DATE"].map(parse_date))
    df["flag_bad_pay_date"] = (df["PAY_DATE"] != "") & df["pay_date"].isna()

    remark_stored = (df["COLD_STORAGE"] == "") & df["REMARKS"].isin(["CS lot", "cold storage"])
    df["stored"] = df["COLD_STORAGE"].isin(STORAGES) | remark_stored

    blank = df["PARTY_CODE"] == ""
    df["party_code"] = df["PARTY_CODE"]
    df.loc[blank, "party_code"] = [f"TMP{i:04d}" for i in range(1, blank.sum() + 1)]

    keep = ["source_file", "source_row", "TXN_NO", "txn_date", "type", "TYPE", "party_code",
            "variety", "grade", "stalk", "quantity_qtl", "quantity_unit", "rate_per_qtl", "amount",
            "file_amount", "pay_date", "stored", "COLD_STORAGE", "MARKET", "VILLAGE",
            "flag_test", "flag_one_bag", "flag_blank_stalk", "flag_amount_differs",
            "flag_bad_pay_date"]
    return df[keep], set_aside


def counts(raw, loaded, set_aside):
    table = pd.DataFrame({
        "read": raw.groupby("source_file").size(),
        "loaded": loaded.groupby("source_file").size(),
        "set_aside": set_aside.groupby("source_file").size(),
    }).fillna(0).astype(int).rename_axis("source_file")
    if not (table["read"] == table["loaded"] + table["set_aside"]).all():
        sys.exit("Stopped: counts do not reconcile")
    return table


def checksum(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_log(table, before, after):
    """Text of the load log: counts per file and checksums. No personal data."""
    lines = ["# Load log", "",
             "| File | Rows in file | Raw table | Loaded | Set aside | Difference |",
             "|---|---|---|---|---|---|"]
    for name, r in table.iterrows():
        lines.append(f"| {name} | {r['read']} | {r['raw_table']} | {r['loaded']} "
                     f"| {r['set_aside']} | {r['read'] - r['loaded'] - r['set_aside']} |")
    t = table.sum()
    lines.append(f"| Total | {t['read']} | {t['raw_table']} | {t['loaded']} | {t['set_aside']} "
                 f"| {t['read'] - t['loaded'] - t['set_aside']} |")
    lines += ["", f"Raw file: {ZIP.name}", f"SHA-256 before loading: {before}",
              f"SHA-256 after loading:  {after}",
              "Checksums match: " + ("yes" if before == after else "NO")]
    return "\n".join(lines) + "\n"


def main():
    before = checksum(ZIP)
    from pipeline.validate import validate

    raw = read_zip(ZIP)
    validate(raw)
    loaded, set_aside = clean(raw)
    table = counts(raw, loaded, set_aside)
    OUT.mkdir(parents=True, exist_ok=True)
    # Raw table: every row of every file, without names and phone numbers.
    raw_table = raw.drop(columns=PERSONAL)
    raw_table.to_parquet(OUT / "raw_transactions.parquet", index=False)
    stored = pd.read_parquet(OUT / "raw_transactions.parquet")
    table.insert(1, "raw_table", stored.groupby("source_file").size())
    if not (table["raw_table"] == table["read"]).all():
        sys.exit("Stopped: the raw table does not match the files")
    loaded.to_parquet(OUT / "transactions.parquet", index=False)
    set_aside.to_csv(OUT / "set_aside.csv", index=False)
    table.to_csv(OUT / "counts.csv")
    after = checksum(ZIP)
    LOG.parent.mkdir(exist_ok=True)
    LOG.write_text(load_log(table, before, after), encoding="utf-8")
    if before != after:
        sys.exit("Stopped: the raw file changed during loading")
    print(table.to_string())
    print(f"Read {len(raw)}, loaded {len(loaded)}, set aside {len(set_aside)}")
    print(f"Checksums match. Log written to {LOG}")


if __name__ == "__main__":
    main()
