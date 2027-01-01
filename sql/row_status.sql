-- Adds a status to the raw table and counts rows per status.
-- Inputs: raw_table (every ledger row) and labels (one row per ledger row).

ALTER TABLE raw_table ADD COLUMN status VARCHAR DEFAULT '';

-- name: before
SELECT status, COUNT(*) AS row_count FROM raw_table GROUP BY status ORDER BY status;

UPDATE raw_table SET status = labels.status
FROM labels
WHERE raw_table.source_file = labels.source_file
  AND raw_table.source_row = labels.source_row;

-- name: after
SELECT status, COUNT(*) AS row_count FROM raw_table GROUP BY status ORDER BY status;

-- name: check
SELECT
  COUNT(*) AS total_rows,
  SUM(CASE WHEN status IN ('loaded', 'loaded with correction', 'set aside') THEN 1 ELSE 0 END) AS labelled,
  SUM(CASE WHEN status = '' THEN 1 ELSE 0 END) AS blank
FROM raw_table;
