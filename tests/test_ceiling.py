import pandas as pd
import pytest

from alphaceiling.ceiling import plurality_ceiling


def frame(rows):
    return pd.DataFrame(rows, columns=["unit", "rater", "value", "status"])


def test_strict_majority_and_no_majority_share():
    # u1: unanimous -> every held-out coder is matched by the other two (3 hits)
    # u2: a,c agree; holding b out leaves a unique plurality that b contradicts (1 trial, 0 hits)
    rows = [
        ("u1", "a", "x", "observed"), ("u1", "b", "x", "observed"), ("u1", "c", "x", "observed"),
        ("u2", "a", "x", "observed"), ("u2", "b", "y", "observed"), ("u2", "c", "x", "observed"),
    ]
    out = plurality_ceiling(frame(rows), k=3)
    assert out["units"] == 2
    assert out["strict"]["trials"] == 4
    assert out["strict"]["accuracy"] == pytest.approx(0.75)
    assert out["tie_broken"]["trials"] == 6
    assert out["tie_broken"]["accuracy"] == pytest.approx(5 / 6, abs=1e-4)
    assert out["tie_share"] == pytest.approx(1 - 4 / 6, abs=1e-4)


def test_inapplicable_rows_change_the_stratum():
    rows = [
        ("u1", "a", "x", "observed"), ("u1", "b", "x", "observed"),
        ("u1", "c", "x", "observed"), ("u1", "d", None, "inapplicable"),
    ]
    assert plurality_ceiling(frame(rows), k=3)["units"] == 1
    assert plurality_ceiling(frame(rows), k=4)["units"] == 0


def test_two_coders_are_rejected():
    rows = [("u1", "a", "x", "observed"), ("u1", "b", "y", "observed")]
    with pytest.raises(ValueError):
        plurality_ceiling(frame(rows), k=2)


def test_empty_stratum_reports_null_not_zero():
    rows = [("u1", "a", "x", "observed"), ("u1", "b", "y", "observed")]
    out = plurality_ceiling(frame(rows), k=3)
    assert out["units"] == 0
    assert out["strict"]["accuracy"] is None
