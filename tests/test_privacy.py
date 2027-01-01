import pandas as pd

from pipeline.privacy import personal_values, search


def test_search_finds_a_name_and_a_phone(tmp_path):
    raw = pd.DataFrame({"PARTY_NAME": ["Abcde Fghij", "test"], "MOBILE": ["9000000001", ""]})
    names, phones = personal_values(raw)
    (tmp_path / "clean.log").write_text("F1 loaded", encoding="utf-8")
    (tmp_path / "leak.log").write_text("ABCDE FGHIJ 9000000001", encoding="utf-8")
    searched, found, _ = search([tmp_path], names, phones)
    assert searched == 2
    assert list(found.values()) == [2]
