import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import serve


def test_soft_unverified_rows_do_not_trip_precision_gate():
    # cooling-like: 16 rows, 1 verified, 15 heuristic-only (noclause/badnum)
    out = {"rows": 16, "verified": 1, "wrong": 15, "hard_wrong": 0, "soft_wrong": 15,
           "precision_est": 1 / 16, "precision_gate": 1.0, "floor": 0.6,
           "by_reason": {}, "soft_by_reason": {"noclause": 10, "badnum": 5}, "suspects": []}
    d = serve._hc_register_defects(out)
    assert not any(x.startswith(("R_PRECISION:", "R_SUSPECT:")) for x in d), d
    # hard wrong (nodoc/superseded) still trips the gate
    out2 = dict(out, hard_wrong=1, precision_gate=0.5, by_reason={"nodoc": 1})
    d2 = serve._hc_register_defects(out2)
    assert d2 and d2[0].startswith("R_PRECISION:"), d2
    out3 = dict(out, hard_wrong=2, precision_gate=1 / 3, by_reason={"nodoc": 2})
    assert any(x.startswith("R_PRECISION:") for x in serve._hc_register_defects(out3))


if __name__ == "__main__":
    test_soft_unverified_rows_do_not_trip_precision_gate(); print("ok")
