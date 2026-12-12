"""Unit tests for PSI drift detection."""

import math
import pytest

from lab.drift import drift_level, psi


def test_psi_identical_and_empty_distributions():
    dist = {"giao_tre": 0.4, "hang_hong": 0.3, "sai_dia_chi": 0.2, "hoan_tien": 0.1}
    assert psi(dist, dist) == 0.0
    assert psi({}, {}) == 0.0


def test_psi_is_symmetric():
    a = {"giao_tre": 0.5, "hang_hong": 0.3, "khac": 0.2}
    b = {"giao_tre": 0.2, "hang_hong": 0.5, "khac": 0.3}
    val_ab = psi(a, b)
    val_ba = psi(b, a)
    assert val_ab > 0.0
    assert val_ab == pytest.approx(val_ba)


def test_psi_missing_category_uses_eps_without_error():
    expected = {"giao_tre": 0.7, "hang_hong": 0.3}
    actual = {"giao_tre": 0.7, "hoan_tien": 0.3}
    eps = 1e-4

    val = psi(expected, actual, eps=eps)
    expected_val = (eps - 0.3) * math.log(eps / 0.3) + (0.3 - eps) * math.log(0.3 / eps)
    assert val == pytest.approx(expected_val)


def test_psi_shifted_distribution_and_drift_level_thresholds():
    base = {
        "giao_tre": 0.2,
        "hang_hong": 0.2,
        "sai_dia_chi": 0.2,
        "hoan_tien": 0.2,
        "khac": 0.2,
    }
    shifted = {
        "giao_tre": 0.65,
        "hang_hong": 0.15,
        "sai_dia_chi": 0.1,
        "hoan_tien": 0.05,
        "khac": 0.05,
    }
    val = psi(base, shifted)
    assert val > 0.2
    assert drift_level(val) == "drift"

    assert drift_level(0.0) == "stable"
    assert drift_level(0.099) == "stable"
    assert drift_level(0.1) == "watch"
    assert drift_level(0.2) == "watch"
    assert drift_level(0.201) == "drift"
