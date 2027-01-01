"""Check every ledger column on every run. A failed check stops the run."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

try:
    import pandera.pandas as pa
except ImportError:  # older pandera
    import pandera as pa

DATE = r"\d{4}-\d{2}-\d{2}|\d{2}-\d{2}-\d{4}|\d{2}/\d{2}/\d{2}(\d{2})?|\d{1,2}-[A-Za-z]{3}-\d{2}(\d{2})?|\d{2}\.\d{2}\.\d{4}"


def matches(pattern):
    return lambda s: s.str.fullmatch(pattern)


def one_of(*values):
    return lambda s: s.isin(values)


def positive(s):
    return pd.to_numeric(s, errors="coerce") > 0


def date_in_year(s):
    from pipeline.ingest import parse_date

    dates = pd.to_datetime(s.map(parse_date))
    return dates.between("2025-12-01", "2026-11-30")


# column: (what is allowed, check)
RULES = {
    "TXN_NO": ("GC and five digits", matches(r"GC\d{5}")),
    "TXN_DATE": ("a date from December 2025 to November 2026", date_in_year),
    "TYPE": ("a known type", one_of("Purchase", "PUR", "Kharidu", "Sale", "SALE", "Ammakam")),
    "PARTY_CODE": ("blank, or B/F and digits", matches(r"([BF]\d+)?")),
    "PARTY_NAME": ("not blank", lambda s: s.str.strip() != ""),
    "MOBILE": ("blank or ten digits", matches(r"(\d{10})?")),
    "VILLAGE": ("blank, or a name without long numbers",
                lambda s: ~s.str.contains(r"\d{5}", regex=True)),
    "VARIETY": ("a known variety", one_of(
        "Teja", "TEJA", "S17", "Teja (S17)", "334", "S4", "Sannam", "Sannam 334", "Kaddi",
        "341", "341 Byadgi", "Byadgi type")),
    "GRADE": ("a known grade", one_of(
        "Best", "A", "Super", "Fancy", "Medium", "B", "Avg",
        "Tallu", "Seconds", "C", "Discoloured")),
    "QTY": ("a positive number", positive),
    "UNIT": ("Bag, Qtl or Kg", one_of("Bag", "Qtl", "Kg")),
    "RATE": ("a positive number", positive),
    "AMOUNT": ("a positive number", positive),
    "MARKET": ("a known market", one_of(
        "", "Cold storage sale", "Direct", "Export", "Farm gate",
        "Guntur", "Guntur APMC", "Guntur yard")),
    "PAY_DATE": ("blank or a date in a known format", matches(f"({DATE})?")),
    "REMARKS": ("a known remark", one_of("", "CS lot", "cold storage", "moisture", "white patch")),
    "COLD_STORAGE": ("a known storage value",
                     one_of("", "CS-2", "Sri Venkateswara CS", "Y")),
    "STALK": ("a known stalk value", one_of("", "With stalk", "with", "Stemless", "SL")),
}

SCHEMA = pa.DataFrameSchema(
    {name: pa.Column(checks=pa.Check(check, error=allowed))
     for name, (allowed, check) in RULES.items()},
    strict=True,  # no missing or extra columns
)


RESULT = Path("logs/validation_result.md")
LISTED = Path("logs/duplicates_and_test_rows.csv")


def listed_rows(raw):
    """Every duplicate row and test row, with its reason. No names or phone numbers."""
    source = [c for c in raw.columns if c not in ("source_file", "source_row")]
    duplicate = raw.duplicated(source)
    test = raw["PARTY_NAME"].str.lower().str.contains("test") & ~duplicate
    columns = ["source_file", "source_row", "TXN_NO"]
    first = raw.loc[duplicate, columns].assign(reason="exact duplicate: set aside")
    second = raw.loc[test, columns].assign(reason="marked test: kept until the client decides")
    return pd.concat([first, second]).sort_values(["source_file", "source_row"])


def validate(raw):
    """Print a result for every column. Stop if any fails. Never prints a value."""
    data = raw.drop(columns=["source_file", "source_row"])
    failed = {}
    try:
        SCHEMA.validate(data, lazy=True)
    except pa.errors.SchemaErrors as error:
        for _, case in error.failure_cases.iterrows():
            if pd.isna(case["index"]):
                sys.exit(f"Stopped: validation failed, columns do not match: "
                         f"{case['column']} {case['failure_case']}")
            row = raw.loc[case["index"]]
            failed.setdefault(case["column"], []).append(
                f"{row['source_file']} row {row['source_row']}")

    lines = ["# Validation result", "", f"Rows checked: {len(raw)}", "",
             "| Column | Rule | Result |", "|---|---|---|"]
    for column, (allowed, _) in RULES.items():
        bad = failed.get(column, [])
        result = f"FAIL, {len(bad)} rows, first: {bad[0]}" if bad else "PASS"
        print(f"{column:13} {result}  ({allowed})")
        lines.append(f"| {column} | {allowed} | {result} |")

    RESULT.parent.mkdir(exist_ok=True)
    RESULT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    rows = listed_rows(raw)
    rows.to_csv(LISTED, index=False)
    print(f"Duplicate and test rows listed in {LISTED}: {len(rows)}")
    if failed:
        sys.exit("Stopped: validation failed for " + ", ".join(failed))


def main():
    from pipeline.ingest import ZIP, read_zip

    raw = read_zip(ZIP)
    validate(raw)
    print(f"Validation passed: {len(RULES)} columns, {len(raw)} rows")


if __name__ == "__main__":
    main()
