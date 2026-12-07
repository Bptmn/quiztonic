"""Time checks for the regression tests of hostile inputs (security reviews of F-41).

An absolute limit must hold on a slow or busy machine (the GitHub runner is about twice as slow
as a laptop, and a second suite may run alongside): ``assert_fast`` allows ``CEILING_S``, an
order of magnitude below what most guarded inputs cost before their fix, so that only a
regression fails it. Where the old cost was a few seconds at a size a test can afford,
``assert_grows_linearly`` compares two sizes on the same machine instead: four times the input
takes about four times as long in linear time, sixteen in quadratic time.
"""

import time
from collections.abc import Callable

CEILING_S = 5.0


def assert_fast[T](run: Callable[[], T], *, before: str, ceiling_s: float = CEILING_S) -> T:
    """Run ``run`` once and return its result; fail if it took ``ceiling_s`` or more.

    ``before`` says what the input cost before its fix, for the failure message.
    """
    start = time.perf_counter()
    result = run()
    elapsed = time.perf_counter() - start
    assert elapsed < ceiling_s, f"{elapsed:.2f} s, above {ceiling_s} s (before its fix: {before})"
    return result


def best_time(prepare: Callable[[], Callable[[], object]], repeat: int = 3) -> float:
    """The shortest of ``repeat`` timings of a run that ``prepare`` builds afresh each time,
    outside the timing (a tree that the run changes, say)."""
    best = float("inf")
    for _ in range(repeat):
        run = prepare()
        start = time.perf_counter()
        run()
        best = min(best, time.perf_counter() - start)
    return best


def assert_grows_linearly(
    prepare: Callable[[int], Callable[[], object]], size: int, *, max_ratio: float = 8.0
) -> None:
    """Fail if a run on four times ``size`` takes ``max_ratio`` times as long or more: about 4
    in linear time, about 16 in quadratic time. Best of three at each size."""
    small = best_time(lambda: prepare(size))
    large = best_time(lambda: prepare(4 * size))
    ratio = large / max(small, 1e-6)
    assert ratio < max_ratio, f"x{ratio:.1f} for 4 times the input ({small:.3f} s, {large:.3f} s)"
