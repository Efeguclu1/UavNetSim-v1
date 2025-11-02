# tests/test_thz_noise_scaling.py
import simpy
from utils import config as cfg
from simulator.simulator import Simulator

def _run(sim_time_us=2_000_000):
    env = simpy.Environment()
    M = getattr(cfg, "THZ_NUM_SUBBANDS", 4)
    channel_states = {i: [] for i in range(M)}
    sim = Simulator(seed=2025, env=env, channel_states=channel_states, n_drones=cfg.NUMBER_OF_DRONES)
    env.run(until=sim_time_us)
    return sim

def _avg_sinr(sim):
    vals = []
    for rows in sim.sinr_samples.values():
        vals += [r["sinr_db"] for r in rows]
    assert vals, "SINR örnek yok"
    return sum(vals)/len(vals)

def test_noise_scaling_delta_about_6db(monkeypatch):
    monkeypatch.setattr(cfg, "MAC_MODE", "THZ", raising=False)

    monkeypatch.setattr(cfg, "THZ_NUM_SUBBANDS", 1, raising=False)
    sim1 = _run()
    s1 = _avg_sinr(sim1)

    monkeypatch.setattr(cfg, "THZ_NUM_SUBBANDS", 4, raising=False)
    sim4 = _run()
    s4 = _avg_sinr(sim4)

    delta = s4 - s1
    # 10*log10(4)=6.02 dB; küçük nümerik sapma için ±1.5 dB tolerans
    assert 4.5 <= delta <= 7.5, f"Beklenen ~6 dB; ölçülen {delta:.2f} dB"
