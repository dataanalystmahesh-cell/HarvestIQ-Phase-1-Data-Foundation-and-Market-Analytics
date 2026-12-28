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


# column: (what is allowed, check)
RULES = {
    "TXN_NO": ("GC and five digits", matches(r"GC\d{5}")),
    "TXN_DATE": ("a date in a known format", matches(DATE)),
    "TYPE": ("a known type", one_of("Purchase", "PUR", "Kharidu", "Sale", "SALE", "Ammakam")),
    "PARTY_CODE": ("blank, or B/F and digits", matches(r"([BF]\d+)?")),
    "PARTY_NAME": ("not blank", lambda s: s.str.strip() != ""),
    "MOBILE": ("blank or ten digits", matches(r"(\d{10})?")),
    "VILLAGE": ("text", lambda s: s.map(lambda v: isinstance(v, str))),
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


def validate(raw):
    """Stop with the column, rule, file and row. Never prints the value."""
    data = raw.drop(columns=["source_file", "source_row"])
    try:
        SCHEMA.validate(data, lazy=True)
    except pa.errors.SchemaErrors as error:
        messages = []
        for _, case in error.failure_cases.head(20).iterrows():
            if pd.isna(case["index"]):
                messages.append(f"columns do not match: {case['check']}")
            else:
                row = raw.loc[case["index"]]
                messages.append(f"{row['source_file']} row {row['source_row']}: "
                                f"{case['column']} must be {case['check']}")
        sys.exit("Stopped: validation failed\n" + "\n".join(messages))


def main():
    from pipeline.ingest import ZIP, read_zip

    raw = read_zip(ZIP)
    validate(raw)
    print(f"Validation passed: {len(RULES)} columns, {len(raw)} rows")


if __name__ == "__main__":
    main()
