"""Label every ledger row: loaded, loaded with a stated correction, or set aside."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.ingest import ZIP, clean, read_zip  # noqa: E402

LOGS = Path("logs")
KEY = ["source_file", "source_row"]


def corrections(row):
    """Every change made to one loaded row, in words. No names or phone numbers."""
    notes = []
    for label, old, new in [("TYPE", "TYPE", "type"), ("VARIETY", "VARIETY", "variety"),
                            ("GRADE", "GRADE", "grade")]:
        if row[old] != row[new]:
            notes.append(f"{label} {row[old]} read as {row[new]}")
    if row["STALK"] != row["stalk"]:
        notes.append(f"STALK {row['STALK'] or 'blank'} read as {row['stalk']}")
    if row["UNIT"] != "Qtl":
        notes.append(f"quantity converted from {row['UNIT']} to quintals")
    if float(row["RATE"]) < 1000:
        notes.append("rate per kg converted to per quintal")
    if row["flag_amount_differs"]:
        notes.append("file amount differs, quantity x rate used")
    if row["PARTY_CODE"] == "":
        notes.append("temporary party code given")
    if row["flag_bad_pay_date"]:
        notes.append("impossible payment date treated as unpaid")
    return "; ".join(notes)


def label_rows(raw):
    """One output row for every input row."""
    loaded, set_aside = clean(raw)
    source = [c for c in raw.columns if c not in KEY]

    # Loaded rows: put the original values beside the cleaned ones.
    originals = raw[KEY + ["VARIETY", "GRADE", "STALK", "UNIT", "RATE", "PARTY_CODE"]]
    both = loaded.drop(columns=[c for c in originals.columns if c in loaded and c not in KEY])
    both = both.merge(originals, on=KEY, how="left", validate="one_to_one")
    both["detail"] = both.apply(corrections, axis=1)
    both["status"] = both["detail"].map(
        lambda d: "loaded with correction" if d else "loaded")
    for flag, text in [("flag_test", "marked test, kept until client decides"),
                       ("flag_one_bag", "one-bag entry with odd name, kept until client decides")]:
        both.loc[both[flag], "detail"] = both.loc[both[flag], "detail"].map(
            lambda d: f"{d}; {text}" if d else text)

    # Set-aside rows: say which row each one copies.
    first = raw.drop_duplicates(source)[source + KEY]
    copies = raw.loc[raw.duplicated(source)].merge(first, on=source, suffixes=("", "_first"))
    copies["status"] = "set aside"
    copies["detail"] = ("exact duplicate of " + copies["source_file_first"]
                        + " row " + copies["source_row_first"].astype(str))

    columns = KEY + ["TXN_NO", "status", "detail"]
    out = pd.concat([both[columns], copies[columns]]).sort_values(KEY, ignore_index=True)
    if len(out) != len(raw) or len(copies) != len(set_aside) or out[KEY].duplicated().any():
        sys.exit("Stopped: not every row has exactly one label")
    return out


def main():
    out = label_rows(read_zip(ZIP))
    LOGS.mkdir(exist_ok=True)
    out.to_csv(LOGS / "row_status.csv", index=False)
    table = pd.crosstab(out["source_file"], out["status"], margins=True, margins_name="Total")
    lines = ["# Row status summary", "",
             "| File | " + " | ".join(table.columns) + " |",
             "|---" * (len(table.columns) + 1) + "|"]
    for name, r in table.iterrows():
        lines.append(f"| {name} | " + " | ".join(str(v) for v in r) + " |")
    lines += ["", "The reason or correction for each row is in row_status.csv."]
    (LOGS / "row_status_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(table.to_string())


if __name__ == "__main__":
    main()
