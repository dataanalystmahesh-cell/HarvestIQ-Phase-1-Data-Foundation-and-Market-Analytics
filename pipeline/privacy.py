"""Search logs, outputs and repository files for farmer names and phone numbers.

Usage: python pipeline/privacy.py [folder ...]   (default: this project folder)
Prints file names and counts only, never the name or number that was found.
"""
import io
import re
import sys
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.ingest import ZIP, read_zip  # noqa: E402

SKIP = {".venv", ".git", "__pycache__", ".pytest_cache", "raw"}
PLACEHOLDER = "test|dummy|demo|trial|sample"
REPORT = Path("logs/privacy_check.md")


def personal_values(raw):
    """Real names and phone numbers from the raw files (placeholders left out)."""
    names = raw["PARTY_NAME"].str.strip().str.lower()
    names = names[(names.str.len() >= 4) & ~names.str.contains(PLACEHOLDER)]
    phones = raw["MOBILE"].str.strip()
    return set(names), set(phones[phones.str.len() == 10])


def text_of(path):
    """Readable text of a file, including parquet, Word and Excel files."""
    if path.suffix == ".parquet":
        return pd.read_parquet(path).to_csv(index=False)
    if path.suffix in {".docx", ".xlsx", ".zip"}:
        with zipfile.ZipFile(path) as z:
            return " ".join(z.read(n).decode("utf-8", "ignore") for n in z.namelist())
    if path.suffix == ".pdf":
        return None
    return path.read_bytes().decode("utf-8", "ignore")


def search(folders, names, phones):
    """Return (files searched, {file: matches}, files that could not be read)."""
    pattern = None
    if names:
        words = "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True))
        pattern = re.compile(rf"(?<![a-z])(?:{words})(?![a-z])")
    searched, found, unread = 0, {}, []
    for folder in folders:
        for path in sorted(Path(folder).rglob("*")):
            if not path.is_file() or SKIP & set(path.relative_to(folder).parts[:-1]):
                continue
            text = text_of(path)
            if text is None:
                unread.append(str(path))
                continue
            searched += 1
            matches = len(pattern.findall(text.lower())) if pattern else 0
            matches += sum(1 for number in re.findall(r"(?<!\d)\d{10}(?!\d)", text)
                           if number in phones)
            if matches:
                found[str(path)] = matches
    return searched, found, unread


def main():
    names, phones = personal_values(read_zip(ZIP))
    searched, found, unread = search(sys.argv[1:] or ["."], names, phones)
    lines = ["# Privacy check", "",
             f"Searched for {len(names)} names and {len(phones)} phone numbers.",
             f"Files searched: {searched}", f"Files with a match: {len(found)}"]
    lines += [f"- {name}: {count} matches" for name, count in found.items()]
    lines += [f"- not searched (check by hand): {name}" for name in unread]
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    if found:
        sys.exit("Stopped: personal data found")


if __name__ == "__main__":
    main()
