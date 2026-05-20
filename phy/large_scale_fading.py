import math
from simulator.log import logger
from utils import config
from utils.util_function import euclidean_distance_3d, euclidean_distance_2d

# Import THz logger for validation
from phy.thz_logger import get_logger


def sinr_calculator(my_drone, main_drones_list, all_transmitting_drones_list):
    """
    Calculate signal-to-interference-plus-noise ratio

    Parameters:
        my_drone: receiver drone
        main_drones_list: list of drones that wants to transmit packet to receiver
        all_transmitting_drones_list: list of all drones currently transmitting packet

    Returns:
        List of sinr of each main drone
    """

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
    General path loss model - automatically selects between standard and THz models
    based on config.CHANNEL_MODEL setting.

    Parameters:
        receiver: the drone that receives the packet
        transmitter: the drone that sends the packet

    Returns:
        path loss (linear scale, as a ratio)
    """
    
    if config.CHANNEL_MODEL == "THz":
        path_loss = thz_path_loss(receiver, transmitter)
        return path_loss
    else:
        path_loss = standard_path_loss(receiver, transmitter)
        # DEBUG: Show standard model calculation when DEBUG_CHANNEL_MODEL is enabled
        if hasattr(config, 'DEBUG_CHANNEL_MODEL') and config.DEBUG_CHANNEL_MODEL:
            distance = euclidean_distance_3d(receiver.coords, transmitter.coords)
            path_loss_db = -10 * math.log10(path_loss) if path_loss > 0 else float('inf')
            print(f"  [Standard] Tx:{transmitter.identifier} -> Rx:{receiver.identifier} | "
                  f"d={distance:.1f}m, f={config.CARRIER_FREQUENCY/1e9:.2f}GHz | PL={path_loss_db:.1f}dB")
        return path_loss


def standard_path_loss(receiver, transmitter):
    """
    Standard path loss model of line-of-sight (LoS) channels without system loss
    Used for IEEE 802.11 and similar frequencies.

    References:
        [1] J. Sabzehali, et al., "Optimizing number, placement, and backhaul connectivity of multi-UAV networks," in
            IEEE Internet of Things Journal, vol. 9, no. 21, pp. 21548-21560, 2022.

    Parameters:
        receiver: the drone that receives the packet
        transmitter: the drone that sends the packet

    Returns:
        path loss (linear scale)
    """

    c = config.LIGHT_SPEED
    fc = config.CARRIER_FREQUENCY
    alpha = config.PATH_LOSS_EXPONENT  # path loss exponent

    distance = euclidean_distance_3d(receiver.coords, transmitter.coords)

    if distance != 0:
        path_loss = (c / (4 * math.pi * fc * distance)) ** alpha
        pl_db = -10 * math.log10(path_loss)
    else:
        path_loss = 1
        pl_db = 0

    # LOG the path loss calculation for validation
    thz_log = get_logger()
    if thz_log.enabled and distance > 0:
        altitude = (receiver.coords[2] + transmitter.coords[2]) / 2
        thz_log.log_path_loss(
            tx_id=transmitter.identifier,
            rx_id=receiver.identifier,
            distance=distance,
            altitude=altitude,
            frequency=fc,
            path_loss_db=pl_db,
            channel_model="standard"
        )

    return path_loss


def thz_path_loss(receiver, transmitter):
    """
    THz band path loss model based on:
    M. Erdem, A. Saleem, O. Gurbuz, C. Ecemis, and A. Saeed,
    "A Simple Analytical Model for THz Band Path Loss,"
    IEEE Communications Letters, vol. 27, no. 3, pp. 996-1000, March 2023.

    This model considers:
        - Free space path loss (FSPL)
        - Molecular absorption loss (altitude-dependent)

    Parameters:
        receiver: the drone that receives the packet
        transmitter: the drone that sends the packet

    Returns:
        path loss (linear scale, as a ratio for multiplying with transmit power)
    """
    
    # Import THz channel module
    from phy.thz_channel import thz_path_loss_linear, thz_path_loss_db, get_average_altitude
    
    # Get 3D distance
    distance = euclidean_distance_3d(receiver.coords, transmitter.coords)
    
    if distance == 0:
        return 1.0
    
    # Calculate average altitude of the communication link
    altitude = get_average_altitude(receiver.coords, transmitter.coords)
    
    # Get THz parameters from config
    frequency = config.THZ_FREQUENCY
    band = config.THZ_BAND
    warn = config.THZ_WARN_OUT_OF_RANGE
    
    # Calculate path loss using THz model
    path_loss = thz_path_loss_linear(distance, altitude, frequency, band, warn_out_of_range=warn)
    
    # Calculate path loss in dB for logging
    pl_db = thz_path_loss_db(distance, altitude, frequency, band, warn_out_of_range=False)
    
    # LOG the path loss calculation for validation
    thz_log = get_logger()
    if thz_log.enabled:
        thz_log.log_path_loss(
            tx_id=transmitter.identifier,
            rx_id=receiver.identifier,
            distance=distance,
            altitude=altitude,
            frequency=frequency,
            path_loss_db=pl_db,
            channel_model="THz"
        )
    
    # DEBUG: Print THz path loss calculations when DEBUG_CHANNEL_MODEL is enabled
    if hasattr(config, 'DEBUG_CHANNEL_MODEL') and config.DEBUG_CHANNEL_MODEL:
        print(f"  [THz] Tx:{transmitter.identifier} -> Rx:{receiver.identifier} | "
              f"d={distance:.1f}m, h={altitude:.1f}m, f={frequency/1e12:.2f}THz | PL={pl_db:.1f}dB")
    
    return path_loss


def probabilistic_los_path_loss(receiver, transmitter):
    """
    Probabilistic LoS path loss model
    Note: This model is designed for standard frequencies and may not be suitable for THz.

    References:
        [1] A. Al-Hourani, S. Kandeepan and S. Lardner, "Optimal LAP Altitude for Maximum Coverage," in IEEE Wireless
            Communications Letters, vol. 3, no. 6, pp. 569-572, 2014.
        [2] J. Sabzehali, et al., "Optimizing number, placement, and backhaul connectivity of multi-UAV networks," in
            IEEE Internet of Things Journal, vol. 9, no. 21, pp. 21548-21560, 2022.

    Parameters:
        receiver: the drone that receives the packet
        transmitter: the drone that sends the packet

    Returns:
        path loss (linear scale)
    """
    
    if config.CHANNEL_MODEL == "THz":
        logger.warning("probabilistic_los_path_loss is not validated for THz. Using thz_path_loss instead.")
        return thz_path_loss(receiver, transmitter)

    c = config.LIGHT_SPEED
    fc = config.CARRIER_FREQUENCY
    alpha = 2  # path loss exponent
    eta_los = 0.1
    eta_nlos = 21
    a = 4.88
    b = 0.429

    distance = euclidean_distance_3d(receiver.coords, transmitter.coords)
    horizontal_dist = euclidean_distance_2d(receiver.coords, transmitter.coords)
    vertical_dist = abs(receiver.coords[2] - transmitter.coords[2])
    
    # Avoid division by zero
    if vertical_dist == 0:
        elevation_angle = 90
    else:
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
    """
    Calculate maximum communication range based on current channel model.
    
    Returns:
        Maximum communication range in meters
    """
    
    if config.CHANNEL_MODEL == "THz":
        return thz_maximum_communication_range()
    else:
        return standard_maximum_communication_range()


def standard_maximum_communication_range():
    """
    Calculate maximum communication range for standard (IEEE 802.11) channel model.
    
    Returns:
        Maximum communication range in meters
    """
    c = config.LIGHT_SPEED
    fc = config.CARRIER_FREQUENCY
    alpha = config.PATH_LOSS_EXPONENT
    transmit_power_db = 10 * math.log10(config.TRANSMITTING_POWER)
    noise_power_db = 10 * math.log10(config.NOISE_POWER)
    snr_threshold_db = config.SNR_THRESHOLD

    path_loss_db = transmit_power_db - noise_power_db - snr_threshold_db

    max_comm_range = (c * (10 ** (path_loss_db / (alpha * 10)))) / (4 * math.pi * fc)

    return max_comm_range


def thz_maximum_communication_range():
    """
    Calculate maximum communication range for THz channel model.
    
    Note: THz range depends significantly on altitude. This function calculates
    the range at mid-altitude of the map.
    
    Returns:
        Maximum communication range in meters
    """
    from phy.thz_channel import thz_maximum_communication_range as thz_max_range
    
    # Use mid-altitude of the map
    altitude = config.MAP_HEIGHT / 2
    
    max_range = thz_max_range(
        altitude=altitude,
        frequency_hz=config.THZ_FREQUENCY,
        transmit_power_w=config.TRANSMITTING_POWER,
        noise_power_w=config.NOISE_POWER,
        snr_threshold_db=config.SNR_THRESHOLD,
        band=config.THZ_BAND
    )
    
    return max_range


# ======================= UTILITY FUNCTIONS ======================== #

def get_path_loss_db(receiver, transmitter):
    """
    Get path loss in dB between two drones.
    
    Parameters:
        receiver: the drone that receives the packet
        transmitter: the drone that sends the packet
    
    Returns:
        Path loss in dB
    """
    path_loss_linear = general_path_loss(receiver, transmitter)
    
    if path_loss_linear <= 0:
        return float('inf')
    
    path_loss_db = -10 * math.log10(path_loss_linear)
    return path_loss_db


def get_received_power_dbm(receiver, transmitter, transmit_power_w=None):
    """
    Calculate received power in dBm.
    
    Parameters:
        receiver: the drone that receives the packet
        transmitter: the drone that sends the packet
        transmit_power_w: transmit power in Watts (uses config value if None)
    
    Returns:
        Received power in dBm
    """
    if transmit_power_w is None:
        transmit_power_w = config.TRANSMITTING_POWER
    
    path_loss_linear = general_path_loss(receiver, transmitter)
    received_power_w = transmit_power_w * path_loss_linear
    received_power_dbm = 10 * math.log10(received_power_w * 1000)  # Convert to dBm
    
    return received_power_dbm


def print_link_budget(receiver, transmitter):
    """
    Print detailed link budget information between two drones.
    
    Parameters:
        receiver: the drone that receives the packet
        transmitter: the drone that sends the packet
    """
    distance = euclidean_distance_3d(receiver.coords, transmitter.coords)
    path_loss_db = get_path_loss_db(receiver, transmitter)
    rx_power_dbm = get_received_power_dbm(receiver, transmitter)
    tx_power_dbm = 10 * math.log10(config.TRANSMITTING_POWER * 1000)
    noise_dbm = 10 * math.log10(config.NOISE_POWER * 1000)
    snr_db = rx_power_dbm - noise_dbm
    
    print("=" * 50)
    print("Link Budget Analysis")
    print("=" * 50)
    print(f"Channel Model: {config.CHANNEL_MODEL}")
    if config.CHANNEL_MODEL == "THz":
        print(f"Frequency: {config.THZ_FREQUENCY/1e12:.4f} THz (Band {config.THZ_BAND})")
        avg_altitude = (receiver.coords[2] + transmitter.coords[2]) / 2
        print(f"Average Altitude: {avg_altitude:.1f} m")
    else:
        print(f"Frequency: {config.CARRIER_FREQUENCY/1e9:.2f} GHz")
    print(f"Distance: {distance:.2f} m")
    print("-" * 50)
    print(f"Tx Power: {tx_power_dbm:.2f} dBm")
    print(f"Path Loss: {path_loss_db:.2f} dB")
    print(f"Rx Power: {rx_power_dbm:.2f} dBm")
    print(f"Noise Floor: {noise_dbm:.2f} dBm")
    print(f"SNR: {snr_db:.2f} dB")
    print(f"SNR Threshold: {config.SNR_THRESHOLD} dB")
    print(f"Link Status: {'✓ Connected' if snr_db >= config.SNR_THRESHOLD else '✗ Disconnected'}")
    print("=" * 50)