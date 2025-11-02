# tests/test_thz_isolation_unit.py
import types
import math
from utils import config as cfg
from phy.large_scale_fading import _thz_sinr_db_list

class _Sim:
    def __init__(self, drones):
        self.drones = drones

class _Drone:
    def __init__(self, sim, drone_id, coords):
        self.simulator = sim
        self.identifier = drone_id
        self.coords = coords

def _build_scene(d_main=150.0, d_int=150.0):
    # Rx orijinde: (0,0,20)
    # Tx ana hat: (+d_main, 0, 20)
    # Interferer: (0, +d_int, 20)
    rx = _Drone(None, 2, (0.0, 0.0, 20.0))
    tx = _Drone(None, 0, (d_main, 0.0, 20.0))
    it = _Drone(None, 1, (0.0, d_int, 20.0))
    sim = _Sim([tx, it, rx])
    tx.simulator = sim
    it.simulator = sim
    rx.simulator = sim
    return tx, it, rx

def test_same_vs_diff_subband_gap():
    # Parametreleri THz’e sabitle
    assert cfg.MAC_MODE == "THZ"

    tx, itf, rx = _build_scene(d_main=150.0, d_int=150.0)

    sub = 0
    main_list = [[tx.identifier, sub]]

    # 1) Aynı subbandda interferer → güçlü girişim
    all_tx_same = [[tx.identifier, sub], [itf.identifier, sub]]
    sinr_same = _thz_sinr_db_list(rx, main_list, all_tx_same)[0]

    # 2) Farklı subband → girişim sayılmaz
    all_tx_diff = [[tx.identifier, sub], [itf.identifier, sub+1]]
    sinr_diff = _thz_sinr_db_list(rx, main_list, all_tx_diff)[0]

    gap = sinr_diff - sinr_same
    # “Kağıt üstü” beklenen fark yüksek; ≥15 dB’lik net bir ayrışma isteyelim
    assert gap >= 15.0, f"İzolasyon zayıf: {gap:.2f} dB (same={sinr_same:.2f}, diff={sinr_diff:.2f})"
