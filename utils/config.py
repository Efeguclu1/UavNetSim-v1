import logging
from utils.ieee_802_11 import IeeeStandard

IEEE_802_11 = IeeeStandard().b_802_11
# ---------------------- visualization toggles -------------------- #
ENABLE_PLOTS = False   # scatter, figure vs. tüm anlık çizimleri kapatır
ENABLE_GIF   = False   # simülasyon bitiminde GIF üretimini kapatır

# ---------------------- THz mode & params ----------------------- #
MAC_MODE = "THZ"   # "THZ" | "WIFI"

THZ_CENTER_FREQ_HZ = 340e9
THZ_TOTAL_BW_HZ    = 10e9
THZ_NUM_SUBBANDS   = 4

# Anten/beam (lineer kazançlar)
THZ_GTX_MAX_LINEAR = 10**(25/10)   # ≈ 25 dB
THZ_GRX_MAX_LINEAR = 10**(25/10)
THZ_GTX_MIN_LINEAR = 1.0
THZ_GRX_MIN_LINEAR = 1.0

# Güç & gürültü
THZ_TX_POWER_W     = 0.5
THZ_NOISE_PSD_W_HZ = 10**(-174/10) * 1e-3   # -174 dBm/Hz -> W/Hz

# Moleküler soğurma a(f) ~ 1/m #0.033, 0.002, 0.01
THZ_ALPHA_PER_M_DEFAULT = 0.01
THZ_ALPHA_LUT = {
    # Örnek: 330e9: 0.0031, 340e9: 0.0033, 350e9: 0.0036,
}

# THz tahsis periyodu (ileride Hungarian/round-robin için)
THZ_ALLOC_PERIOD_US = 5_000.0

# Aşırı kötü kanalda çöküşü önlemek için minimum hız
THZ_MIN_RATE_BPS = 1e6


# --------------------- simulation parameters --------------------- #
MAP_LENGTH = 600  # m, length of the map
MAP_WIDTH = 600  # m, width of the map
MAP_HEIGHT = 100  # m, height of the map
SIM_TIME = 10 * 1e6  # us, total simulation time
NUMBER_OF_DRONES = 2  # number of drones in the network
GRID_RESOLUTION = 20  # grid the map for path planning
STATIC_CASE = 0  # whether to simulate a static network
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
INITIAL_ENERGY = 20 * 1e3  # in joule
ENERGY_THRESHOLD = 2000  # in joule
MAX_QUEUE_SIZE = 200  # maximum size of drone's queue

"""
# ----------------------- radio parameters ----------------------- #
TRANSMITTING_POWER = 0.1  # in Watt
LIGHT_SPEED = 3 * 1e8  # light speed (m/s)
CARRIER_FREQUENCY = IEEE_802_11['carrier_frequency']  # carrier frequency (Hz)
NOISE_POWER = 4 * 1e-11  # noise power (Watt)
RADIO_SWITCHING_TIME = 100  # us, the switching time of the transceiver mode
SNR_THRESHOLD = IEEE_802_11['snr_threshold']
"""
# ----------------------- radio parameters ----------------------- #
from math import log2

TRANSMITTING_POWER = 0.1  # legacy (WIFI için)
LIGHT_SPEED = 3 * 1e8

if MAC_MODE == "THZ":
    # THz frekansı PHY modelinde kullanılsın
    CARRIER_FREQUENCY = THZ_CENTER_FREQ_HZ

    # SNR eşiği: şimdilik 802.11 eşiklerini kullanmaya devam edebiliriz.
    # (decode filtresi için) İstersen 10 dB yapıp kalibre edebilirsin.
    SNR_THRESHOLD = IeeeStandard().b_802_11['snr_threshold']

    # Tek subband genişliği
    THZ_SUB_BW_HZ = THZ_TOTAL_BW_HZ / THZ_NUM_SUBBANDS
    TRANSMITTING_POWER = THZ_TX_POWER_W
    NOISE_POWER        = THZ_NOISE_PSD_W_HZ * THZ_SUB_BW_HZ  # N = N0 * B_sub
    # MAC zamanlaması için "etkin" bit hızı (eşik SNR’da)
    SNR_th_lin = 10 ** (SNR_THRESHOLD / 10)
    BIT_RATE   = THZ_SUB_BW_HZ * log2(1 + SNR_th_lin)

    # Legacy kodun kullandığı "BANDWIDTH" da subband olsun
    BANDWIDTH  = THZ_SUB_BW_HZ

    # NOT: NOISE_POWER legacy Wi-Fi hesaplarında kullanılıyor.
    # THz dalında zaten NOISE_PSD kullanıyoruz.
else:
    CARRIER_FREQUENCY = IeeeStandard().b_802_11['carrier_frequency']
    NOISE_POWER       = 4 * 1e-11
    SNR_THRESHOLD     = IeeeStandard().b_802_11['snr_threshold']
    BIT_RATE          = IeeeStandard().b_802_11['bit_rate']
    BANDWIDTH         = IeeeStandard().b_802_11['bandwidth']

# ---------------------- packet parameters ----------------------- #
VARIABLE_PAYLOAD_LENGTH = 0  # whether to consider random payload length of data packet
AVERAGE_PAYLOAD_LENGTH = 1024 * 8  # in bit, 1024 bytes
MAXIMUM_PAYLOAD_VARIATION = 1600  # in bit
MAX_TTL = NUMBER_OF_DRONES + 1  # maximum time-to-live value
PACKET_LIFETIME = 10 * 1e6  # 10s
IP_HEADER_LENGTH = 20 * 8  # header length in network layer, 20 byte
MAC_HEADER_LENGTH = 14 * 8  # header length in mac layer, 14 byte

# ---------------------- physical layer -------------------------- #
PATH_LOSS_EXPONENT = 2  # for large-scale fading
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
SENSING_RANGE = 750  # in meter, defines the area where a sending node can disturb a transmission from a third node

# --------------------- mac layer parameters --------------------- #
SLOT_DURATION = IEEE_802_11['slot_duration']
SIFS_DURATION = IEEE_802_11['SIFS']
DIFS_DURATION = SIFS_DURATION + (2 * SLOT_DURATION)
CW_MIN = 31  # initial contention window size
ACK_TIMEOUT = ACK_PACKET_LENGTH / BIT_RATE * 1e6 + SIFS_DURATION + 50  # maximum waiting time for ACK, in us
MAX_RETRANSMISSION_ATTEMPT = 5
