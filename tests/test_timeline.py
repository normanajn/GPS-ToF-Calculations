"""GPS-referenced beam timeline: measured ND epoch -> target and other sites."""
from pathlib import Path

import pytest

from gps_tof.calc import compute_timeline, compute_baseline
from gps_tof.config import load_yaml
from gps_tof.constants import C
from gps_tof.model import Problem, Baseline

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def nova():
    return Problem.from_dict(load_yaml(ROOT / "config" / "nova.yaml"))


def test_anchor_is_141_turns_plus_218_us(nova):
    g = compute_timeline(nova)
    t_mi = 141 * 588 / 53.1034e6
    assert g["anchor_from_shifts"]
    assert g["t_anchor_us"] == pytest.approx((t_mi + 218e-6) * 1e6, abs=1e-9)
    assert g["t_anchor_us"] == pytest.approx(1779.256, abs=1e-3)


def test_target_time_is_anchor_minus_target_to_nd_flight(nova):
    g = compute_timeline(nova)
    L = compute_baseline(nova, Baseline("target", "nd"))["result"]["L_m"]
    assert g["L_origin_anchor_m"] == pytest.approx(L, abs=1e-9)
    assert g["t_origin_us"] == pytest.approx(g["t_anchor_us"] - L / C * 1e6, abs=1e-9)
    assert g["t_origin_us"] == pytest.approx(1775.9389, abs=1e-4)
    rows = {r["id"]: r for r in g["sites"]}
    assert rows["target"]["is_origin"] and rows["target"]["t_us"] == pytest.approx(g["t_origin_us"], abs=1e-12)
    assert rows["nd"]["is_anchor"] and rows["nd"]["t_us"] == pytest.approx(g["t_anchor_us"], abs=1e-9)
    # FD via the target differs from "ND epoch + ND->FD chord" only by the ND's off-chord geometry (< 0.1 µs)
    b = compute_baseline(nova, Baseline("nd", "fd"))
    assert rows["fd"]["t_us"] == pytest.approx(b["total"]["t_us"], abs=0.1)


def test_explicit_anchor_overrides_shifts():
    d = load_yaml(ROOT / "config" / "nova.yaml")
    d["timing_anchor"] = dict(d["timing_anchor"], us=1779.0, uncertainty_us=0.5)
    g = compute_timeline(Problem.from_dict(d))
    assert not g["anchor_from_shifts"]
    assert g["t_anchor_us"] == pytest.approx(1779.0)
    assert g["uncertainty_us"] == pytest.approx(0.5)


def test_anchor_needs_epoch_or_shifts():
    d = load_yaml(ROOT / "config" / "nova.yaml")
    d["timing_shifts"] = []
    with pytest.raises(ValueError):
        Problem.from_dict(d)


def test_measured_offset_uncertainty_in_budget_and_anchor(nova):
    g = compute_timeline(nova)
    assert g["uncertainty_us"] == pytest.approx(0.050)           # explicit: RF term cancels in the measured epoch
    assert not g["uncertainty_from_shifts"]
    b = compute_baseline(nova, Baseline("nd", "fd"))
    items = {i["source"]: i for i in b["error_budget"]["items"]}
    meas = [i for k, i in items.items() if k.startswith("Measured GPS -> ND residual offset")]
    assert len(meas) == 1 and meas[0]["sigma_ns"] == pytest.approx(50.0) and meas[0]["combined"]
    assert meas[0]["sigma_ticks"] == pytest.approx(3.2)


def test_anchor_uncertainty_defaults_to_shifts_in_quadrature():
    d = load_yaml(ROOT / "config" / "nova.yaml")
    d["timing_anchor"] = {k: v for k, v in d["timing_anchor"].items() if k != "uncertainty_us"}
    g = compute_timeline(Problem.from_dict(d))
    rf = 1561.255965e-6 / 53.1034e6 * 1000.0 * 1e9               # ns (29.4): |Δt_MI| / f_RF × 1 kHz
    assert g["uncertainty_from_shifts"]
    assert g["uncertainty_us"] * 1e3 == pytest.approx((50.0 ** 2 + rf ** 2) ** 0.5, rel=1e-6)
