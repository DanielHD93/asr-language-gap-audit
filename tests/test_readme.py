"""README blocks are generated from the summary rows and checked by verify."""

from audit import evaluate, readme
from tests.test_pipeline import CFG, _records

RUN_CFG = {**CFG, "model": {"name": "small", "compute_type": "int8"}}


def _records_with_env():
    recs = _records()
    for r in recs:
        r["env"] = {"cpu": "Test CPU", "cpu_threads": 4}
    return recs


def test_tables_use_language_specific_number_format():
    rows, _ = evaluate.evaluate(CFG, _records())
    de = readme.results_table(rows, CFG, "sauber", "de")
    en = readme.results_table(rows, CFG, "sauber", "en")
    assert "| Deutsch `de_de` | 10 | 12,5 % [" in de and "| Referenz |" in de
    assert "| German `de_de` | 10 | 12.5% [" in en and "| reference |" in en
    assert "**verfehlt**" in de and "**missed**" in en           # Ukrainian output is Russian
    assert "100 % · 0 von 10" in de and "100% · 0 of 10" in en  # script ok, no Ukrainian letters
    assert de.index("Türkisch") < de.index("Ukrainisch")        # sorted by WER after the reference


def test_update_and_check(tmp_path):
    recs = _records_with_env()
    rows, _ = evaluate.evaluate(CFG, recs)
    blocks = readme.blocks(rows, recs, RUN_CFG)
    path = tmp_path / "README.md"
    path.write_text("".join(f"x\n<!-- generated:{name} -->\nold\n<!-- /generated:{name} -->\n" for name in blocks),
                    encoding="utf-8")
    assert readme.check(path, blocks) == list(blocks)
    assert readme.update(path, blocks) == []
    assert readme.check(path, blocks) == []
    path.write_text(path.read_text(encoding="utf-8").replace("12,5 %", "12,4 %"), encoding="utf-8")
    assert readme.check(path, blocks) == ["results-de"]


def test_runtime_text():
    recs = _records_with_env()
    text = readme.runtime_text(recs, RUN_CFG, "de")
    assert text.startswith("Rechenzeit: 30 Aufnahmen mit zusammen 2 min Audio auf Test CPU, 4 Threads")
    assert "Echtzeitfaktor 0,20" in text
