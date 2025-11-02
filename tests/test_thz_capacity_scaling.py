# tests/test_thz_capacity_scaling.py
import math
import simpy
from utils import config as cfg
from simulator.simulator import Simulator
from phy.large_scale_fading import capacity_bps_from_sinr_db, thz_subband_bw_hz

def _run(M, t_us=2_000_000):
    """M subband ile kısa koşu. M'i geri döndür ki toplam kapasiteyi ona göre hesaplayalım."""
    env = simpy.Environment()
    m_old = getattr(cfg, "THZ_NUM_SUBBANDS", 4)
    cfg.THZ_NUM_SUBBANDS = M
    channel_states = {i: [] for i in range(M)}
    sim = Simulator(seed=2025, env=env, channel_states=channel_states, n_drones=cfg.NUMBER_OF_DRONES)
    env.run(until=t_us)
    # config’i eski haline al (yan etkisiz test)
    cfg.THZ_NUM_SUBBANDS = m_old
    return sim, M

def _avg_total_capacity_gbps(sim, M):
    """SINR örneklerinden per-subband kapasiteyi hesapla, sonra M ile çarp."""
    bw = thz_subband_bw_hz()  # per-subband BW
    vals = []
    for rows in sim.sinr_samples.values():
        vals += [capacity_bps_from_sinr_db(r["sinr_db"], bandwidth_hz=bw) for r in rows]
    assert vals, "SINR örnek yok"
    per_sub_avg = sum(vals) / len(vals)
    total = per_sub_avg * M
    return total / 1e9  # Gbps

def _avg_snr_lin(sim):
    s = [10 ** (r["sinr_db"] / 10.0) for rows in sim.sinr_samples.values() for r in rows]
    assert s, "SINR örnek yok"
    return sum(s) / len(s)

def test_total_capacity_scales_with_M():
    # M=1 koşusu
    sim1, M1 = _run(1)
    c1 = _avg_total_capacity_gbps(sim1, M1)
    S = _avg_snr_lin(sim1)

    # M=4 koşusu
    sim4, M4 = _run(4)
    c4 = _avg_total_capacity_gbps(sim4, M4)

    ratio_meas = c4 / c1
    # Teorik beklenen oran: log2(1+4S)/log2(1+S). %10 toleransla kabul edelim.
    ratio_theory = math.log2(1 + 4 * S) / math.log2(1 + S)
    assert ratio_meas >= 0.9 * ratio_theory, \
        f"Ölçeklenme zayıf: ölçülen {ratio_meas:.2f}×, teorik {ratio_theory:.2f}×"
