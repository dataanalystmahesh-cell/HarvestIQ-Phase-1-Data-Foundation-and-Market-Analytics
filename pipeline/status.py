"""Put a status on every raw row with sql/row_status.sql and log the counts."""
import sys
from pathlib import Path

import duckdb
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.ingest import ZIP, read_zip  # noqa: E402
from pipeline.labels import label_rows  # noqa: E402

SQL = Path("sql/row_status.sql")
RAW = Path("data/clean/raw_transactions.parquet")
OUT = Path("data/clean/raw_with_status.parquet")
LOG = Path("logs/status_counts.md")


def statements(text):
    """Split the SQL file into (name or None, statement) pairs."""
    for block in text.split(";"):
        lines = block.strip().splitlines()
        name = next((x.split(":", 1)[1].strip() for x in lines if x.startswith("-- name:")), None)
        query = "\n".join(x for x in lines if not x.startswith("--")).strip()
        if query:
            yield name, query


def as_table(frame):
    head = "| " + " | ".join(frame.columns) + " |"
    rows = ["| " + " | ".join("(blank)" if v == "" else str(v) for v in r) + " |"
            for r in frame.itertuples(index=False)]
    return "\n".join([head, "|---" * len(frame.columns) + "|", *rows])


def main():
    con = duckdb.connect()
    con.register("raw_view", pd.read_parquet(RAW))
    con.register("labels", label_rows(read_zip(ZIP))[["source_file", "source_row", "status"]])
    con.execute("CREATE TABLE raw_table AS SELECT * FROM raw_view")

    results = {}
    for name, query in statements(SQL.read_text(encoding="utf-8")):
        cursor = con.execute(query)
        if name:
            results[name] = cursor.df()

    check = results["check"].iloc[0]
    if check["blank"] != 0 or check["labelled"] != check["total_rows"]:
        sys.exit("Stopped: some rows do not have exactly one label")

    con.execute("SELECT * FROM raw_table").df().to_parquet(OUT, index=False)
    text = "\n\n".join(["# Row status counts",
                        "Query file: sql/row_status.sql",
                        "## Before labelling", as_table(results["before"]),
                        "## After labelling", as_table(results["after"]),
                        "## Check", as_table(results["check"].astype(int))])
    LOG.parent.mkdir(exist_ok=True)
    LOG.write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
