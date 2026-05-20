import logging
from utils.ieee_802_11 import IeeeStandard

IEEE_802_11 = IeeeStandard().b_802_11

# ======================= DEBUG SETTINGS ======================== #
# Set to True to see channel model debug messages (prints every path loss calculation)
# WARNING: This will generate a LOT of output during simulation!
DEBUG_CHANNEL_MODEL = True  # Set to True only for debugging

# --------------------- simulation parameters --------------------- #
# ======================= CHANNEL MODEL SELECTION ======================= #
# Options: "standard" (IEEE 802.11 at 2.4 GHz) or "THz" (Terahertz band)
# CHANGE THIS TO SWITCH BETWEEN MODELS
CHANNEL_MODEL = "standard"  # <-- CHANGE TO "standard" for 2.4 GHz

# ======================= ROUTING PROTOCOL SELECTION ======================= #
# Options: "greedy", "opar", "dsdv"
ROUTING_PROTOCOL = "dsdv"  # <-- CHANGE TO SWITCH ROUTING PROTOCOL

# Map size depends on channel model
# THz: validated for 1-100m distance, so use smaller map
# Standard: works at longer distances
if CHANNEL_MODEL == "THz":
    MAP_LENGTH = 150   # m, length of the map (reduced for THz)
    MAP_WIDTH = 150   # m, width of the map (reduced for THz)
    MAP_HEIGHT = 300   # m, height of the map
else:
    MAP_LENGTH = 150  # m, length of the map (original for standard)
    MAP_WIDTH = 150   # m, width of the map (original for standard)
    MAP_HEIGHT = 300  # m, height of the map

SIM_TIME = 30 * 1e6  # us, total simulation time
NUMBER_OF_DRONES = 10  # number of drones in the network

# Grid resolution depends on map size
if CHANNEL_MODEL == "THz":
    GRID_RESOLUTION = 7  # grid the map for path planning (adjusted for smaller map)
else:
    GRID_RESOLUTION = 10  # original value

STATIC_CASE = 1  # whether to simulate a static network
HETEROGENEOUS = 0  # heterogeneous network support (in terms of speed)
LOGGING_LEVEL = logging.INFO  # whether to print the detail information during simulation

# ---------- hardware parameters of drone (rotary-wing) -----------#
PROFILE_DRAG_COEFFICIENT = 0.012
AIR_DENSITY = 1.225  # kg/m^3
ROTOR_SOLIDITY = 0.05  # defined as the ratio of the total blade area to disc area
ROTOR_DISC_AREA = 0.79  # m^2
BLADE_ANGULAR_VELOCITY = 400  # radians/second
ROTOR_RADIUS = 0.5  # m
INCREMENTAL_CORRECTION_FACTOR = 0.1
AIRCRAFT_WEIGHT = 100  # Newton
ROTOR_BLADE_TIP_SPEED = 500
MEAN_ROTOR_VELOCITY = 7.2  # mean rotor induced velocity in hover
FUSELAGE_DRAG_RATIO = 0.3
INITIAL_ENERGY = 100 * 1e3  # in joule
ENERGY_THRESHOLD = 2000  # in joule
MAX_QUEUE_SIZE = 200  # maximum size of drone's queue

# ======================= THz CHANNEL PARAMETERS ======================== #
# Reference: Erdem et al., "A Simple Analytical Model for THz Band Path Loss"
# IEEE Communications Letters, vol. 27, no. 3, March 2023

# THz Band Selection: 1 for Band 1 (0.79-0.91 THz), 2 for Band 2 (0.93-0.94 THz)
THZ_BAND = 1

# THz Carrier Frequency (Hz)
# Band 1 range: 0.79e12 - 0.91e12 Hz
# Band 2 range: 0.93e12 - 0.94e12 Hz
# Default: 0.79e12 Hz (start of Band 1, used in paper's validation figures)
THZ_FREQUENCY = 0.79e12  # Hz (0.79 THz)

# THz-specific hardware parameters

THZ_TRANSMITTING_POWER = 1.0   # in Watt (increased from 0.1W for THz)
THZ_ANTENNA_GAIN = 20          # dB (directional THz antenna gain)
THZ_NOISE_POWER = 1e-12        # in Watt (better THz receiver, was 4e-11)
THZ_SNR_THRESHOLD = 6          # dB (minimum SNR for successful reception)


# Warn when operating outside validated model range
THZ_WARN_OUT_OF_RANGE = False  # Set to False to reduce console spam

# ======================= STANDARD CHANNEL PARAMETERS =================== #
# (IEEE 802.11 parameters - used when CHANNEL_MODEL = "standard")
STANDARD_CARRIER_FREQUENCY = IEEE_802_11['carrier_frequency']  # 2.4 GHz
STANDARD_SNR_THRESHOLD = IEEE_802_11['snr_threshold']

# ======================= ACTIVE RADIO PARAMETERS ======================= #
# These are set based on CHANNEL_MODEL selection
if CHANNEL_MODEL == "THz":
    # For THz: use higher power and include antenna gain effect
    # Effective power = Tx_power * 10^(antenna_gain/10)
    TRANSMITTING_POWER = THZ_TRANSMITTING_POWER * (10 ** (THZ_ANTENNA_GAIN / 10))
    CARRIER_FREQUENCY = THZ_FREQUENCY
    NOISE_POWER = THZ_NOISE_POWER
    SNR_THRESHOLD = THZ_SNR_THRESHOLD
    ANTENNA_GAIN = THZ_ANTENNA_GAIN
else:  # "standard"
    TRANSMITTING_POWER = 0.1  # in Watt
    CARRIER_FREQUENCY = STANDARD_CARRIER_FREQUENCY
    NOISE_POWER = 4e-11  # noise power (Watt)
    SNR_THRESHOLD = STANDARD_SNR_THRESHOLD
    ANTENNA_GAIN = 0  # No additional antenna gain for standard

LIGHT_SPEED = 3e8  # light speed (m/s)
RADIO_SWITCHING_TIME = 100  # us, the switching time of the transceiver mode

# ---------------------- packet parameters ----------------------- #
VARIABLE_PAYLOAD_LENGTH = 0  # whether to consider random payload length of data packet
AVERAGE_PAYLOAD_LENGTH = 1024 * 8  # in bit, 1024 bytes
MAXIMUM_PAYLOAD_VARIATION = 1600  # in bit
MAX_TTL = NUMBER_OF_DRONES + 1  # maximum time-to-live value
PACKET_LIFETIME = 10 * 1e6  # 10s
IP_HEADER_LENGTH = 20 * 8  # header length in network layer, 20 byte
MAC_HEADER_LENGTH = 14 * 8  # header length in mac layer, 14 byte

# ---------------------- physical layer -------------------------- #
PATH_LOSS_EXPONENT = 2  # for large-scale fading (used in standard model)
PLCP_PREAMBLE = 128 + 16  # including synchronization and SFD (start frame delimiter)
PLCP_HEADER = 8 + 8 + 16 + 16  # including signal, service, length and HEC (header error check)
PHY_HEADER_LENGTH = PLCP_PREAMBLE + PLCP_HEADER  # header length in physical layer, PLCP preamble + PLCP header

ACK_HEADER_LENGTH = 16 * 8  # header length of ACK packet, 16 byte
ACK_PACKET_LENGTH = ACK_HEADER_LENGTH + 14 * 8  # bit

HELLO_PACKET_PAYLOAD_LENGTH = 256  # bit
HELLO_PACKET_LENGTH = IP_HEADER_LENGTH + MAC_HEADER_LENGTH + PHY_HEADER_LENGTH + HELLO_PACKET_PAYLOAD_LENGTH

# define the range of "id" of different types of packets
"""
|--------------|--------------|--------------|--------------|--------------|
0            10000          20000          30000          40000    
|   data pkt   |   hello pkt  |    ack pkt   |    vf pkt    |   grad msg   |
"""
GL_ID_DATA_PACKET = 0
GL_ID_HELLO_PACKET = 10000
GL_ID_ACK_PACKET = 20000
GL_ID_VF_PACKET = 30000
GL_ID_GRAD_MESSAGE = 40000

# ------------------ physical layer parameters ------------------- #
BIT_RATE = IEEE_802_11['bit_rate']
BIT_TRANSMISSION_TIME = 1/BIT_RATE * 1e6
BANDWIDTH = IEEE_802_11['bandwidth']

# Sensing range - adjusted for THz (shorter range due to higher attenuation)
if CHANNEL_MODEL == "THz":
    SENSING_RANGE = 100  # in meter, reduced for THz
else:
    SENSING_RANGE = 750  # in meter, original for standard

# --------------------- mac layer parameters --------------------- #
SLOT_DURATION = IEEE_802_11['slot_duration']
SIFS_DURATION = IEEE_802_11['SIFS']
DIFS_DURATION = SIFS_DURATION + (2 * SLOT_DURATION)
CW_MIN = 31  # initial contention window size
ACK_TIMEOUT = ACK_PACKET_LENGTH / BIT_RATE * 1e6 + SIFS_DURATION + 50  # maximum waiting time for ACK, in us
MAX_RETRANSMISSION_ATTEMPT = 5


# ======================= UTILITY FUNCTIONS ======================== #
def print_channel_config():
    """Print current channel configuration."""
    print("=" * 50)
    print("Channel Configuration")
    print("=" * 50)
    print(f"Channel Model: {CHANNEL_MODEL}")
    if CHANNEL_MODEL == "THz":
        print(f"THz Band: {THZ_BAND}")
        print(f"Frequency: {CARRIER_FREQUENCY/1e12:.4f} THz")
    else:
        print(f"Frequency: {CARRIER_FREQUENCY/1e9:.2f} GHz")
    print(f"Transmit Power: {TRANSMITTING_POWER} W")
    print(f"Noise Power: {NOISE_POWER} W")
    print(f"SNR Threshold: {SNR_THRESHOLD} dB")
    print(f"Map Size: {MAP_LENGTH}m x {MAP_WIDTH}m x {MAP_HEIGHT}m")
    print(f"Sensing Range: {SENSING_RANGE} m")
    print("=" * 50)


# ======================= STARTUP CONFIG MESSAGE ======================== #
# This always prints when config.py is imported so you can verify settings
print("\n" + "=" * 60)
print("  UavNetSim - Configuration")
print("=" * 60)
print(f"  [CONFIG] Routing Protocol: {ROUTING_PROTOCOL}")
print(f"  [CONFIG] Channel Model: {CHANNEL_MODEL}")
if CHANNEL_MODEL == "THz":
    print(f"  [CONFIG] THz Band: {THZ_BAND} ({'0.79-0.91 THz' if THZ_BAND == 1 else '0.93-0.94 THz'})")
    print(f"  [CONFIG] THz Frequency: {THZ_FREQUENCY/1e12:.4f} THz")
    print(f"  [CONFIG] Tx Power: {THZ_TRANSMITTING_POWER} W + {THZ_ANTENNA_GAIN} dB antenna gain")
    print(f"  [CONFIG] Effective Tx: {10*__import__('math').log10(TRANSMITTING_POWER*1000):.1f} dBm")
    print(f"  [CONFIG] Map Size: {MAP_LENGTH}m x {MAP_WIDTH}m x {MAP_HEIGHT}m (reduced for THz)")
else:
    print(f"  [CONFIG] Frequency: {STANDARD_CARRIER_FREQUENCY/1e9:.2f} GHz")
    print(f"  [CONFIG] Tx Power: {TRANSMITTING_POWER} W")
    print(f"  [CONFIG] Map Size: {MAP_LENGTH}m x {MAP_WIDTH}m x {MAP_HEIGHT}m")
print(f"  [CONFIG] Noise Power: {NOISE_POWER} W")
print(f"  [CONFIG] SNR Threshold: {SNR_THRESHOLD} dB")
print(f"  [CONFIG] Sensing Range: {SENSING_RANGE} m")
if DEBUG_CHANNEL_MODEL:
    print(f"  [CONFIG] DEBUG MODE: ON (will print every path loss calculation)")
print("=" * 60 + "\n")