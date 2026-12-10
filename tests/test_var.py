import numpy as np
import pandas as pd
import pytest
from scipy import stats

from risk_model import var as V


def test_normal_var_matches_closed_form():
    var, es = V.normal(0.0, 0.01, 0.99)
    assert var == pytest.approx(0.01 * 2.326348, rel=1e-5)
    assert es == pytest.approx(0.01 * stats.norm.pdf(2.326348) / 0.01, rel=1e-4)


def test_student_t_converges_to_normal_for_large_dof():
    vn, en = V.normal(0.0, 0.01, 0.99)
    vt, et = V.student_t(0.0, 0.01, 1e6, 0.99)
    assert vt == pytest.approx(vn, rel=1e-3)
    assert et == pytest.approx(en, rel=1e-3)


def test_student_t_fatter_tail_than_normal_at_99():
    vn, en = V.normal(0.0, 0.01, 0.99)
    vt, et = V.student_t(0.0, 0.01, 4, 0.99)
    assert et > en


def test_historical_es_at_least_var():
    rng = np.random.default_rng(0)
    x = rng.standard_t(4, 50_000) * 0.01
    var, es = V.historical(x, 0.99)
    assert es >= var > 0


def test_historical_var_on_normal_sample():
    rng = np.random.default_rng(1)
    x = rng.normal(0, 0.01, 400_000)
    var, _ = V.historical(x, 0.99)
    assert var == pytest.approx(0.023263, rel=0.02)


def test_cornish_fisher_equals_normal_without_skew_or_kurtosis():
    rng = np.random.default_rng(2)
    x = rng.normal(0, 0.01, 1_000_000)
    assert V.cornish_fisher(x, 0.99) == pytest.approx(V.normal(x.mean(), x.std(ddof=1), 0.99)[0], rel=0.02)


def test_component_var_sums_to_parametric_total():
    rng = np.random.default_rng(3)
    cov = np.array([[1.0, 0.3, -0.2], [0.3, 2.0, 0.1], [-0.2, 0.1, 0.5]]) * 1e-4
    r = pd.DataFrame(rng.multivariate_normal([0, 0, 0], cov, 20_000), columns=list("ABC"))
    w = pd.Series([0.5, 0.3, 0.2], index=list("ABC"))
    cv = V.component_var(r, w, 0.99)
    total = float(np.sqrt(w @ r.cov() @ w)) * 2.326348
    assert cv["Component VaR"].sum() == pytest.approx(total, rel=1e-4)
    assert cv["Share of VaR"].sum() == pytest.approx(1.0)


def test_monte_carlo_var_close_to_normal_with_large_dof():
    rng = np.random.default_rng(4)
    r = pd.DataFrame(rng.normal(0, 0.01, (5000, 2)), columns=["A", "B"])
    w = pd.Series([0.5, 0.5], index=["A", "B"])
    mc = V.monte_carlo_portfolio(r, w, 0.99, n_sims=200_000, nu=1e4)
    sigma = float(np.sqrt(w @ r.cov() @ w))
    assert mc["VaR"] == pytest.approx(2.326 * sigma, rel=0.05)
