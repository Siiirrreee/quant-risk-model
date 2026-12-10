import numpy as np
import pandas as pd
import pytest

from risk_model import backtest as B
from risk_model import data as D
from risk_model import garch as G


def test_kupiec_accepts_correct_rate_and_rejects_wrong_rate():
    rng = np.random.default_rng(0)
    good = rng.random(10_000) < 0.01
    bad = rng.random(10_000) < 0.03
    assert B.kupiec(good, 0.99)[1] > 0.01
    assert B.kupiec(bad, 0.99)[1] < 1e-6


def test_christoffersen_detects_clustering():
    independent = np.zeros(2000, dtype=bool)
    independent[::100] = True
    clustered = np.zeros(2000, dtype=bool)
    for s in range(0, 2000, 200):
        clustered[s:s + 2] = True
    assert B.christoffersen(independent)[1] > 0.05
    assert B.christoffersen(clustered)[1] < 0.001


def test_traffic_light_zones():
    z = np.zeros(250, dtype=bool)
    assert B.traffic_light(z) == "Green"
    z[:6] = True
    assert B.traffic_light(z) == "Yellow"
    z[:12] = True
    assert B.traffic_light(z) == "Red"


def test_z2_is_zero_when_es_matches_tail_mean_and_rate_is_exact():
    ret = np.array([-0.05] * 10 + [0.0] * 990)
    var = np.full(1000, 0.04)
    es = np.full(1000, 0.05)
    assert B.acerbi_z2(ret, var, es, 0.99) == pytest.approx(0.0)


def test_garch_recovers_persistence_on_simulated_data():
    r = D.synthetic_returns(4000, seed=11)
    prm = G.fit(r)
    assert 0.9 < prm.persistence < 1.0
    assert prm.nu > 2


def test_filter_variance_shape_and_positive():
    r = D.synthetic_returns(500)
    prm = G.fit(r)
    s2 = G.filter_variance(r.to_numpy(), prm)
    assert len(s2) == len(r) + 1
    assert (s2 > 0).all()


def test_rolling_forecasts_use_only_past_data():
    """Changing a future return must not change any earlier forecast."""
    r = D.synthetic_returns(1300, seed=5)
    fc1 = B.rolling_forecasts(r, 0.99, window=250, garch_window=500, refit=50)
    r2 = r.copy()
    r2.iloc[-1] = -0.5
    fc2 = B.rolling_forecasts(r2, 0.99, window=250, garch_window=500, refit=50)
    cols = [c for c in fc1.columns if c[0] != "Realized"]
    pd.testing.assert_frame_equal(fc1[cols], fc2[cols])


def test_portfolio_returns_equal_weight_single_day():
    rets = pd.DataFrame({"A": [0.10], "B": [-0.10]}, index=pd.to_datetime(["2020-01-02"]))
    p = D.portfolio_returns(rets, pd.Series({"A": 0.5, "B": 0.5}))
    assert p.iloc[0] == pytest.approx(0.0)
