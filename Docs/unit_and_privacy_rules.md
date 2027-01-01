# Unit and privacy rules

## Quantity unit

The one unit in the clean data is the **quintal (Qtl)**, 100 kg (BRD requirement R5).
It is held in `quantity_qtl`, with `quantity_unit` = `Qtl`.

| Unit in the ledger | Conversion to quintals |
|---|---|
| Qtl | QTY x 1 |
| Bag (40 kg, BRD rule 1) | QTY x 0.4 |
| Kg | QTY / 100 |

Any other unit stops the run. Rates are converted to rupees per quintal (under 1,000 is per kg).

## Personal data

- Names and phone numbers are dropped when the files are loaded.
- Farmers and buyers appear only as party codes. A row with no code gets a temporary code (TMP0001).
- Village is kept only in local clean data, for volume by village. It is not written to logs.
- Raw files and `data/clean` are never committed.
- Check with `python pipeline/privacy.py`; the result is in `logs/privacy_check.md`.
