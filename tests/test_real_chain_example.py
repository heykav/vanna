"""The real-chain example runs offline on the committed Deribit snapshot."""
import importlib.util
from pathlib import Path

EX = Path(__file__).resolve().parent.parent / "examples" / "real_option_chain.py"


def _load():
    spec = importlib.util.spec_from_file_location("real_option_chain", EX)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_example_runs_on_snapshot_and_matches_exchange(capsys):
    a = _load().main([])
    out = capsys.readouterr().out
    assert "REAL DATA" in out and "Short strangle" in out
    c = a["counts"]
    assert c["two_sided"] + c["one_sided"] + c["no_quote"] + c["too_close_to_expiry"] == c["total"]
    # vanna at Deribit's mark IV reproduces Deribit's mark within a few USD
    errs = [abs(r["model_at_mark_iv"] - r["mark"]) for r in a["rows"] if r["mark"]]
    assert errs and max(errs) < 25.0


def test_version_is_exposed():
    import vanna
    assert vanna.__version__ == "0.2.0"
