"""P1-22: convergence mode re-runs non-force hc_gate during tool rounds."""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import serve  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_fixes_p1_15_fatal_bounce as p15  # noqa: E402


def main():
    assert serve.HC_CONV_EARLY_CHECK_EVERY >= 1
    bad = ["C_SOLUTION_CRASH: `solution.py` 运行失败 rc=1（sec 0.4）；stderr 末尾:\nTraceback"]
    a = p15._agent(bad)
    a.conv_rounds = serve.HC_CONV_EARLY_CHECK_EVERY - 1
    assert asyncio.run(a.hc_conv_early_check()) is False
    assert not a.messages and not a.fatal_bounce_done

    # At the check round: non-force gate runs, fatal bounce fires even though
    # the model never produced a final answer.
    a.conv_rounds = serve.HC_CONV_EARLY_CHECK_EVERY
    assert asyncio.run(a.hc_conv_early_check()) is True
    assert a.fatal_bounce_done is True and a.messages
    msg = a.messages[0]["content"]
    assert "C_SOLUTION_CRASH" in msg and "Verify with tools before finishing" in msg, msg
    assert any("convergence fatal bounce (once)" in s for s in a.logs), a.logs

    # The one bounce is not repeated on later convergence rounds.
    n = len(a.messages)
    a.conv_rounds = serve.HC_CONV_EARLY_CHECK_EVERY * 2
    assert asyncio.run(a.hc_conv_early_check()) is False
    assert len(a.messages) == n

    # Non-fatal defects stay log-only and do not bounce.
    b = p15._agent(["T_SIGN: 符号方向可疑"])
    b.conv_rounds = serve.HC_CONV_EARLY_CHECK_EVERY
    assert asyncio.run(b.hc_conv_early_check()) is False
    assert not b.messages and not b.fatal_bounce_done
    assert any("convergence mode -" in s for s in b.logs), b.logs

    # Outside convergence the helper is inert (final-answer gate handles it).
    c = p15._agent(bad, conv=False)
    c.conv_rounds = serve.HC_CONV_EARLY_CHECK_EVERY
    assert asyncio.run(c.hc_conv_early_check()) is False
    assert not c.messages

    # The main loop calls the helper before the convergence round-cap wrap-up.
    src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "serve.py")).read()
    seg = src[src.index("if HARDCHECK_ENABLED and HC_ROUNDS > 0 and self.convergence:\n        self.conv_rounds += 1"):]
    assert "await self.hc_conv_early_check()" in seg[:400], seg[:400]
    assert seg.index("await self.hc_conv_early_check()") < seg.index("self.conv_rounds >= self.conv_cap")
    print("ok")


if __name__ == "__main__":
    main()
