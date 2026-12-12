"""Unit tests for StickyRouter canary session routing."""

from lab.canary import StickyRouter


def _find_session_id(router: StickyRouter, predicate, prefix: str = "sess") -> str:
    for i in range(10000):
        sid = f"{prefix}-{i}"
        if predicate(router.bucket(sid)):
            return sid
    raise AssertionError("Could not find matching session_id")


def test_sticky_ramp_preserves_initial_cohort():
    router = StickyRouter()
    stable_sid = _find_session_id(router, lambda b: 5 <= b < 25, prefix="ramp-stable")
    canary_sid = _find_session_id(router, lambda b: b < 5, prefix="ramp-canary")

    router.set_percent(5)
    assert router.assign(stable_sid) == "stable"
    assert router.assign(canary_sid) == "canary"

    # Ramping canary percentage up must NOT flip an existing stable session.
    router.set_percent(25)
    assert router.assign(stable_sid) == "stable"
    router.set_percent(50)
    assert router.assign(stable_sid) == "stable"

    # Dropping canary percentage down must NOT flip an existing canary session.
    router.set_percent(0)
    assert router.assign(canary_sid) == "canary"


def test_abort_drains_existing_canary_and_routes_new_to_stable():
    router = StickyRouter()
    router.set_percent(50)

    canary_b = _find_session_id(router, lambda b: b < 50, prefix="c-b")
    canary_a = _find_session_id(router, lambda b: b < 50, prefix="c-a")
    stable_sid = _find_session_id(router, lambda b: b >= 50, prefix="s-keep")
    fresh_zero_sid = _find_session_id(router, lambda b: b == 0, prefix="fresh-zero")

    assert router.assign(canary_b) == "canary"
    assert router.assign(canary_a) == "canary"
    assert router.assign(stable_sid) == "stable"

    drained = router.abort()
    assert router.aborted is True
    assert router.canary_percent == 0
    assert drained == sorted([canary_a, canary_b])

    # Existing sessions stay sticky until ended.
    assert router.assign(canary_a) == "canary"
    assert router.assign(canary_b) == "canary"
    assert router.assign(stable_sid) == "stable"

    # Brand-new sessions (even bucket == 0) route to stable.
    assert router.assign(fresh_zero_sid) == "stable"


def test_end_session_allows_reassignment_to_stable_after_abort():
    router = StickyRouter()
    router.set_percent(50)
    canary_sid = _find_session_id(router, lambda b: b < 50, prefix="drain")

    assert router.assign(canary_sid) == "canary"
    router.abort()
    assert router.assign(canary_sid) == "canary"

    router.end_session(canary_sid)
    assert router.assign(canary_sid) == "stable"
