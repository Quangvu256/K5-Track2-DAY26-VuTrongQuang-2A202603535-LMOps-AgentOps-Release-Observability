"""Test cho Bonus B1: StickyRouter giữ nguyên cohort theo session."""

import pytest

from lab.canary import StickyRouter


def _find_session_with_bucket(router: StickyRouter, low: int, high: int, prefix: str = "s") -> str:
    for i in range(10000):
        sid = f"{prefix}-{i}"
        if low <= router.bucket(sid) < high:
            return sid
    raise AssertionError(f"Không tìm thấy session trong khoảng [{low}, {high})")


def test_existing_session_keeps_cohort_when_percent_changes():
    router = StickyRouter()
    router.set_percent(5)

    # Session có bucket trong [5, 25): ban đầu vào stable, tăng lên 25% vẫn phải giữ stable.
    stay_stable = _find_session_with_bucket(router, 5, 25, prefix="stable")
    assert router.assign(stay_stable) == "stable"

    # Session có bucket < 5: ban đầu vào canary, giảm về 0% vẫn phải giữ canary.
    stay_canary = _find_session_with_bucket(router, 0, 5, prefix="canary")
    assert router.assign(stay_canary) == "canary"

    router.set_percent(25)
    assert router.assign(stay_stable) == "stable"

    router.set_percent(0)
    assert router.assign(stay_canary) == "canary"


def test_abort_blocks_new_sessions_and_returns_sorted_canary_list():
    router = StickyRouter()
    router.set_percent(50)

    c1 = _find_session_with_bucket(router, 0, 50, prefix="c-zeta")
    c2 = _find_session_with_bucket(router, 0, 50, prefix="c-alpha")
    s1 = _find_session_with_bucket(router, 50, 100, prefix="s-beta")

    assert router.assign(c1) == "canary"
    assert router.assign(c2) == "canary"
    assert router.assign(s1) == "stable"

    active_canary = router.abort()
    assert router.aborted is True
    assert router.canary_percent == 0
    assert active_canary == sorted([c1, c2])

    # Session đã gán canary vẫn giữ nguyên cho tới khi end_session để drain có kiểm soát.
    assert router.assign(c1) == "canary"

    # Session mới phải đi stable dù bucket < 50 hoặc set_percent lại.
    new_low = _find_session_with_bucket(router, 0, 5, prefix="new-after-abort")
    router.set_percent(100)
    assert router.assign(new_low) == "stable"


def test_end_session_clears_assignment():
    router = StickyRouter()
    router.set_percent(10)
    sid = _find_session_with_bucket(router, 10, 50, prefix="reopen")
    assert router.assign(sid) == "stable"

    router.end_session(sid)
    router.set_percent(60)
    assert router.assign(sid) == "canary"


def test_set_percent_validates_range():
    router = StickyRouter()
    with pytest.raises(ValueError):
        router.set_percent(-1)
    with pytest.raises(ValueError):
        router.set_percent(101)
