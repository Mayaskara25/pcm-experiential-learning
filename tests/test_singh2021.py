"""Code-to-code regression against Singh et al. 2021 Fig. 9 (values read by eye, about +-1 C)."""
import pytest

from pcmsim.benchmarks import singh2021_peaks


@pytest.mark.parametrize("t_on, height_mm, phi, paper", [
    (10, 2.5, 0.0, 54.5),   # copper only
    (10, 2.5, 0.5, 37.5),   # optimum, PCM clamps near T_m
    (2, 10.0, 0.25, 49.5),  # short pulse, tall layer: optimum shifts to more metal
])
def test_tenth_cycle_peak_matches_paper(t_on, height_mm, phi, paper):
    peaks = singh2021_peaks(height_mm, phi, t_on, cell=0.1e-3)
    assert peaks[-1] == pytest.approx(paper, abs=1.5)
