"""Regression for the Oelkers et al. 2026 skived-copper / hexadecane case (Level 3b validation).

R1, R2 are the values fitted to the HeatFlux-series reference by scripts/validate_oelkers2026.py.
The coarse grid stays within 2 % of the production grid (see docs/validation.md).
"""
import numpy as np
import pytest

from pcmsim.benchmarks import OELKERS_DIR, oelkers2026_load, oelkers2026_zth

R1, R2 = 1.7e-6, 4.449e-4  # K m^2/W
COARSE = dict(nx=8, ny=(1, 8, 8), n_steps=120)
REF = "HeatFlux_series/heating/q_4.25Wcm2_Tf_25.0C_reference_heating.csv"


def _model(Tf, P=27.424):
    t, z = oelkers2026_zth(R1, R2, Tf, P, **COARSE)
    return lambda x: np.interp(np.log(x), np.log(t), z)


def test_reference_curve_regression():
    z = _model(24.998)
    assert z(2.0) == pytest.approx(0.2299, abs=0.005)
    assert z(10.0) == pytest.approx(0.6279, abs=0.005)
    assert z(3500.0) == pytest.approx(0.7773, abs=0.005)


def test_melting_suppresses_impedance_at_tens_of_seconds():
    ref, melt = _model(24.998), _model(17.129)
    assert ref(5.0) - melt(5.0) > 0.2  # latent buffering
    assert abs(ref(3500.0) - melt(3500.0)) < 1e-3  # same steady state in the model


@pytest.mark.skipif(not OELKERS_DIR.exists(), reason="Oelkers dataset not downloaded (not in git)")
def test_reference_fit_against_measurement():
    tm, zm = oelkers2026_load(REF)
    z = _model(24.998)(tm)
    assert np.sqrt(np.mean((z - zm) ** 2)) < 0.08


def test_apparatus_capacity_slows_early_rise_only():
    """Heater-side apparatus mass (IJHMT 2026: 3 J/K) lowers early Zth and leaves the steady value unchanged."""
    t, z0 = oelkers2026_zth(R1, R2, 24.998, 27.424, **COARSE)
    _, z3 = oelkers2026_zth(R1, R2, 24.998, 27.424, c_app=3.0, **COARSE)
    i2 = np.searchsorted(t, 2.0)
    assert z3[i2] < 0.8 * z0[i2]
    assert abs(z3[-1] - z0[-1]) < 1e-3


def test_fin_pcm_contact_delays_melting_only():
    """Fin-PCM contact resistance slows heat into the PCM: less suppression at 5 s, same steady Zth."""
    t, z0 = oelkers2026_zth(R1, R2, 17.129, 27.424, c_app=3.0, **COARSE)
    _, zc = oelkers2026_zth(R1, R2, 17.129, 27.424, c_app=3.0, r_c=2e-3, **COARSE)
    i5 = np.searchsorted(t, 5.0)
    assert zc[i5] > z0[i5] + 0.02
    assert abs(zc[-1] - z0[-1]) < 2e-3
