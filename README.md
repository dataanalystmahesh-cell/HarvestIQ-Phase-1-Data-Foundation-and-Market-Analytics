# HarvestIQ Release 1.0

Dry chilli trading analytics for Sri Lakshmi Chilli Traders, Guntur.

## Setup (Python 3.11 or later)

    python -m venv .venv
    .venv\Scripts\activate        # Windows
    source .venv/bin/activate     # Mac or Linux
    pip install -r requirements.txt
    python -m pytest

## Folders

- `src/`: loading and checking code
- `sql/`: clean tables and measures
- `tests/`: automated tests
- `data/`: local data only, never committed
- `Docs/`: questions, decision log, design document

Never commit ledger files, farmer names or phone numbers.
