import math
from simulator.log import logger
from utils import config
from utils.util_function import euclidean_distance_3d, euclidean_distance_2d



# === THz helpers: paper (3)-(8) ===
def _thz_alpha(f_hz: float) -> float:
    return config.THZ_ALPHA_LUT.get(f_hz, config.THZ_ALPHA_PER_M_DEFAULT)

def _thz_subband_freqs():
    M = config.THZ_NUM_SUBBANDS
    W = config.THZ_TOTAL_BW_HZ
    fc = config.THZ_CENTER_FREQ_HZ
    mid = (M - 1) / 2.0
    return [fc + (W/M) * (m - mid) for m in range(M)]  # m=0..M-1

def _thz_path_gain_linear(f_hz: float, d_m: float) -> float:
    # (c/(4π f))^2 * d^{-2} * exp(-a(f)*d)
    c = config.LIGHT_SPEED
    d = max(d_m, 0.1)
    fspl = (c / (4.0 * math.pi * f_hz)) ** 2 / (d * d)
    return fspl * math.exp(-_thz_alpha(f_hz) * d)

def _thz_sinr_linear(tx, rx, subband_idx: int, active_tx_same_subband_ids):

    
    freqs = _thz_subband_freqs()
    f = freqs[subband_idx]

    dx = tx.coords[0] - rx.coords[0]
    dy = tx.coords[1] - rx.coords[1]
    dz = tx.coords[2] - rx.coords[2]
    d  = math.sqrt(dx*dx + dy*dy + dz*dz)

    # İstenen sinyal: ana lob × ana lob (konservatif hizalama)
    Gt_sig = config.THZ_GTX_MAX_LINEAR
    Gr_sig = config.THZ_GRX_MAX_LINEAR
    h_sig  = _thz_path_gain_linear(f, d)
    Ptx    = config.THZ_TX_POWER_W
    Wm     = config.THZ_TOTAL_BW_HZ / config.THZ_NUM_SUBBANDS
    N0     = config.THZ_NOISE_PSD_W_HZ * Wm
    S      = Ptx * Gt_sig * Gr_sig * h_sig

    # Girişim: aynı subband kullanan her TX için konservatif hizalama
    Gint = config.THZ_GTX_MAX_LINEAR * config.THZ_GRX_MAX_LINEAR
    I = 0.0
    for j in active_tx_same_subband_ids:
        if j == tx.identifier:
            continue
        tj = tx.simulator.drones[j]
        dx = tj.coords[0] - rx.coords[0]
        dy = tj.coords[1] - rx.coords[1]
        dz = tj.coords[2] - rx.coords[2]
        dj = math.sqrt(dx*dx + dy*dy + dz*dz)
        h_int = _thz_path_gain_linear(f, dj)
        I += Ptx * Gint * h_int

    return S / (N0 + I + 1e-30)

def _thz_sinr_db_list(receiver, main_drones_list, all_transmitting_drones_list):
    sim = receiver.simulator
    out_db = []
    for pair in main_drones_list:
        tx_id   = pair[0]
        subband = pair[1]
        tx = sim.drones[tx_id]

        # THz: girişimi yalnızca AYNI subband kullanıcıları oluşturur
        active_same = [x[0] for x in all_transmitting_drones_list if x[1] == subband]

        eta_lin = _thz_sinr_linear(tx, receiver, subband, active_same)
        eta_db  = 10.0 * math.log10(max(eta_lin, 1e-30))
        out_db.append(eta_db)
    return out_db
# === end THz helpers ===


def sinr_calculator(my_drone, main_drones_list, all_transmitting_drones_list):
    """
    calculate signal to signal-to-interference-plus-noise ratio

    Parameters:
        my_drone: receiver drone
        main_drones_list: list of drones that wants to transmit packet to receiver
        all_transmitting_drones_list: list of all drones currently transmitting packet

    Returns:
        List of sinr of each main drone
    """
    # --- THz branch ---
    if getattr(config, "MAC_MODE", "WIFI") == "THZ":
        return _thz_sinr_db_list(my_drone, main_drones_list, all_transmitting_drones_list)

    simulator = my_drone.simulator
    transmit_power = config.TRANSMITTING_POWER
    noise_power = config.NOISE_POWER

    sinr_list = []  # record the sinr of all transmitter
    receiver = my_drone

    for pair in main_drones_list:  # each pair includes the main drone id and the channel id
        main_drone_id = pair[0]  # drone id of main transmitter
        channel_id = pair[1]  # channel id of main transmitter
        transmitter = simulator.drones[main_drone_id]

        interference_list = [x[0] for x in all_transmitting_drones_list]
        channel_list = [x[1] for x in all_transmitting_drones_list]

        main_link_path_loss = general_path_loss(receiver, transmitter)
        receive_power = transmit_power * main_link_path_loss
        interference_power = 0

        real_interference_nodes = []

        for i in range(0, len(interference_list)):
            if interference_list[i] != main_drone_id:  # possible interference
                if my_drone.channel_assigner.adjacent_channel_interference_check(channel_id, channel_list[i]):
                    interference = simulator.drones[interference_list[i]]
                    real_interference_nodes.append(interference_list[i])

                    interference_link_path_loss = general_path_loss(receiver, interference)
                    interference_power += transmit_power * interference_link_path_loss
                else:
                    # it means that two sub-channel is non-overlapping
                    pass

        sinr = 10 * math.log10(receive_power / (noise_power + interference_power))

        if real_interference_nodes:
            logger.info('At time: %s (us) ---- Packets collision: Main node is: %s, interference node is: %s, ',
                        simulator.env.now, main_drone_id, real_interference_nodes)

            simulator.metrics.collision_num += 1
        else:
            pass

        logger.info('At time: %s (us) ---- The SINR of main link between UAV (Tx) %s and UAV (Rx) %s is: %s',
                    simulator.env.now, main_drone_id, receiver.identifier, sinr)

        sinr_list.append(sinr)

    return sinr_list


def general_path_loss(receiver, transmitter):
    """
    General path loss model of line-of-sight (LoS) channels without system loss

    References:
        [1] J. Sabzehali, et al., "Optimizing number, placement, and backhaul connectivity of multi-UAV networks," in
            IEEE Internet of Things Journal, vol. 9, no. 21, pp. 21548-21560, 2022.

    Parameters:
        receiver: the drone that receives the packet
        transmitter: the drone that sends the packet

    Returns:
        path loss
    """

    c = config.LIGHT_SPEED
    fc = config.CARRIER_FREQUENCY
    alpha = 2  # path loss exponent

    distance = euclidean_distance_3d(receiver.coords, transmitter.coords)

    if distance != 0:
        path_loss = (c / (4 * math.pi * fc * distance)) ** alpha
    else:
        path_loss = 1

    return path_loss

def probabilistic_los_path_loss(receiver, transmitter):
    """
    probabilistic loss mode

    References:
        [1] A. Al-Hourani, S. Kandeepan and S. Lardner, "Optimal LAP Altitude for Maximum Coverage," in IEEE Wireless
            Communications Letters, vol. 3, no. 6, pp. 569-572, 2014.
        [2] J. Sabzehali, et al., "Optimizing number, placement, and backhaul connectivity of multi-UAV networks," in
            IEEE Internet of Things Journal, vol. 9, no. 21, pp. 21548-21560, 2022.

    Parameters:
        receiver: the drone that receives the packet
        transmitter: the drone that sends the packet

    Returns:
        path loss
    """

    c = config.LIGHT_SPEED
    fc = config.CARRIER_FREQUENCY
    alpha = 2  # path loss exponent
    eta_los = 0.1
    eta_nlos = 21
    a = 4.88
    b = 0.429

    distance = euclidean_distance_3d(receiver.coords, transmitter.coords)
    horizontal_dist = euclidean_distance_2d(receiver, transmitter)
    vertical_dist = max(receiver.coords[2], transmitter.coords[2])

    elevation_angle = math.atan(horizontal_dist / vertical_dist) * 180 / math.pi

    los_prob = 1 / (1 + a * math.exp(-b * (elevation_angle - a)))
    nlos_prob = 1 - los_prob

    if distance != 0:
        path_loss_los = ((c / (4 * math.pi * fc * distance)) ** alpha) * (10 ** (eta_los / 10))
        path_loss_nlos = ((c / (4 * math.pi * fc * distance)) ** alpha) * (10 ** (eta_nlos / 10))
    else:
        path_loss_los = 1
        path_loss_nlos = 1

    path_loss = los_prob * path_loss_los + nlos_prob * path_loss_nlos
    return path_loss


def maximum_communication_range():
    c = config.LIGHT_SPEED
    fc = config.CARRIER_FREQUENCY
    alpha = config.PATH_LOSS_EXPONENT  # path loss exponent
    transmit_power_db = 10 * math.log10(config.TRANSMITTING_POWER)
    noise_power_db = 10 * math.log10(config.NOISE_POWER)
    snr_threshold_db = config.SNR_THRESHOLD

    path_loss_db = transmit_power_db - noise_power_db - snr_threshold_db

    max_comm_range = (c * (10 ** (path_loss_db / (alpha * 10)))) / (4 * math.pi * fc)

    return max_comm_range


def thz_path_loss(receiver, transmitter):
    """
    Friis * e^{-alpha d} (THz absorpsiyonu)
    """
    c = config.LIGHT_SPEED
    fc = config.CARRIER_FREQUENCY
    alpha_exp = getattr(config, "THZ_ALPHA_PER_M", 0.0)  # 1/m
    d = euclidean_distance_3d(receiver.coords, transmitter.coords)

    if d == 0:
        return 1.0
    # Friis (alpha=2) * absorpsiyon
    pl = (c / (4 * math.pi * fc * d)) ** 2
    pl *= math.exp(-alpha_exp * d)
    return pl





def thz_subband_bw_hz():
    return config.THZ_TOTAL_BW_HZ / config.THZ_NUM_SUBBANDS

def capacity_bps_from_sinr_db(sinr_db: float, bandwidth_hz: float | None = None) -> float:
    """Shannon: C = B * log2(1 + SNR)."""
    if bandwidth_hz is None:
        bandwidth_hz = thz_subband_bw_hz()  # default tek subband
    snr_lin = 10 ** (sinr_db / 10.0)
    return bandwidth_hz * math.log2(1.0 + snr_lin)
