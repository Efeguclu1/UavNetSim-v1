"""
THz Band Path Loss Model - CORRECTED IMPLEMENTATION

Implementation of the analytical THz path loss model from:
    M. Erdem, A. Saleem, O. Gurbuz, C. Ecemis, and A. Saeed,
    "A Simple Analytical Model for THz Band Path Loss,"
    IEEE Communications Letters, vol. 27, no. 3, pp. 996-1000, March 2023.

This model provides path loss as a function of:
    - Distance (d): 1-100 meters
    - Altitude (h): 0-1000 meters (sea-level to 1 km)
    - Frequency (f): Band 1 (0.79-0.91 THz) or Band 2 (0.93-0.94 THz)


    

    
    MATLAB line: a = sum(CoeffExpFit_Band1_B1_A1'.*(f.^[8,7,6,5,4,3,2,1,0]));

Author: Extended for UavNetSim
"""

import math
import warnings

# Speed of light (m/s)
LIGHT_SPEED = 3e8



# Band 1: 0.79-0.91 THz (8th order polynomial)

BAND1_COEFFICIENTS = {
    'C1': 1.0,
    'C2': -0.000411249080709157, 
    'lambda': [
        -78091746.6392514,    
        526711033.070705,     
        -1553926236.73309,   
        2619168573.80666,     
        -2758609352.71924,    
        1859136533.32764,       
        -782938256.675700,    
        188374328.578433,     
        -19824900.2919532,    
    ],
    'powers': [8, 7, 6, 5, 4, 3, 2, 1, 0],  
    'freq_min': 0.79e12,  # Hz
    'freq_max': 0.91e12,  # Hz
}

# Band 2: 0.93-0.94 THz (4th order polynomial)
# From MATLAB: f.^[4,3,2,1,0]
BAND2_COEFFICIENTS = {
    'C1': 1.0,
    'C2': -0.000412570054095517,  # Exact value from MATLAB code
    'lambda': [
        -74680.2770116565,    # λ₀ multiplies f⁴
        280855.548765697,     # λ₁ multiplies f³
        -396103.832267916,    # λ₂ multiplies f²
        248296.029366205,     # λ₃ multiplies f¹
        -58368.5197872873,    # λ₄ multiplies f⁰
    ],
    'powers': [4, 3, 2, 1, 0],  # DESCENDING order!
    'freq_min': 0.93e12,  # Hz
    'freq_max': 0.94e12,  # Hz
}

# Valid ranges from the paper
VALID_DISTANCE_MIN = 1      # meters
VALID_DISTANCE_MAX = 100    # meters
VALID_ALTITUDE_MIN = 0      # meters (sea-level)
VALID_ALTITUDE_MAX = 1000   # meters


def get_band_coefficients(band: int) -> dict:
    """
    Get the coefficients for the specified THz band.
    
    Parameters:
        band: 1 for Band 1 (0.79-0.91 THz) or 2 for Band 2 (0.93-0.94 THz)
    
    Returns:
        Dictionary containing C1, C2, lambda coefficients, powers, and frequency range
    """
    if band == 1:
        return BAND1_COEFFICIENTS
    elif band == 2:
        return BAND2_COEFFICIENTS
    else:
        raise ValueError(f"Invalid band: {band}. Must be 1 or 2.")


def compute_polynomial_sum(frequency_thz: float, coeffs: dict) -> float:
    """
    Compute the polynomial sum: a₂(f) = Σ λᵢ × f^power[i]
    
    
    Parameters:
        frequency_thz: Frequency in THz
        coeffs: Dictionary containing 'lambda' and 'powers' lists
    
    Returns:
        The polynomial sum value (a₂ coefficient)
    """
    lambda_coeffs = coeffs['lambda']
    powers = coeffs['powers']
    
    poly_sum = 0.0
    for i in range(len(lambda_coeffs)):
        poly_sum += lambda_coeffs[i] * (frequency_thz ** powers[i])
    
    return poly_sum


def thz_transmittance(distance: float, altitude: float, frequency_hz: float, band: int = 1) -> float:
    """
    Calculate THz transmittance using the model from the paper.
    
    From MATLAB code:
        a = sum(coeffs .* (f.^powers));  % a₂(f)
        b = C2;
        bH = a * exp(b * h);             % b₁(h,f)
        aH = 1;                          % C₁
        transPred = aH * exp(bH * d);    % τ(d,h,f)
    
    Parameters:
        distance: Distance between transmitter and receiver in meters
        altitude: Altitude of communication in meters
        frequency_hz: Carrier frequency in Hz
        band: THz band (1 or 2)
    
    Returns:
        Transmittance value τ ∈ [0, 1]
    """
    coeffs = get_band_coefficients(band)
    
    # Convert frequency to THz for polynomial calculation
    frequency_thz = frequency_hz / 1e12
    
    C1 = coeffs['C1']  # aH in MATLAB (always 1.0)
    C2 = coeffs['C2']  # b in MATLAB
    
    
    a2 = compute_polynomial_sum(frequency_thz, coeffs)
    
    # Compute b₁(h,f) = a₂(f) × exp(C₂ × h)
    b1 = a2 * math.exp(C2 * altitude)
    
    # Compute transmittance: τ = C₁ × exp(b₁ × d)
    exponent = b1 * distance
    
    # Handle numerical overflow/underflow
    MAX_EXPONENT = 700
    if exponent > MAX_EXPONENT:
        transmittance = 1.0
    elif exponent < -MAX_EXPONENT:
        transmittance = 0.0
    else:
        transmittance = C1 * math.exp(exponent)
    
    # Clamp to valid range [0, 1]
    transmittance = max(0.0, min(1.0, transmittance))
    
    return transmittance


def thz_absorption_loss_db(distance: float, altitude: float, frequency_hz: float, band: int = 1) -> float:
    """
    Calculate THz absorption loss in dB.
    
    From MATLAB code:
        AbsCoeff = -log(Trans) / d;
        AbsorptionLoss_dB = AbsCoeff * d * 10 * log10(e);
    
    Parameters:
        distance: Distance between transmitter and receiver in meters
        altitude: Altitude of communication in meters
        frequency_hz: Carrier frequency in Hz
        band: THz band (1 or 2)
    
    Returns:
        Absorption loss in dB
    """
    transmittance = thz_transmittance(distance, altitude, frequency_hz, band)
    
    if transmittance <= 0:
        return 300.0  # Very high loss (essentially infinite)
    
    abs_coeff = -math.log(transmittance) / distance
    absorption_loss_db = abs_coeff * distance * 10 * math.log10(math.e)
    
    return absorption_loss_db


def thz_fspl_db(distance: float, frequency_hz: float) -> float:
    """
    Calculate Free Space Path Loss (FSPL) in dB.
    
    From MATLAB code:
        PLspread_dB = 20*log10(d) + 20*log10(f_Hz/1e6) + 20*log10(4*pi*1e6/c);
    
    Parameters:
        distance: Distance in meters
        frequency_hz: Frequency in Hz
    
    Returns:
        FSPL in dB
    """
    if distance <= 0:
        return 0.0
    
    
    fspl_db = (20 * math.log10(distance) + 
               20 * math.log10(frequency_hz / 1e6) + 
               20 * math.log10(4 * math.pi * 1e6 / LIGHT_SPEED))
    
    return fspl_db


def thz_path_loss_db(distance: float, altitude: float, frequency_hz: float, band: int = 1, 
                     warn_out_of_range: bool = True) -> float:
    """
    Calculate total THz path loss in dB.
    
    A_pl(d,h,f)[dB] = FSPL[dB] + Absorption[dB]
    
    Parameters:
        distance: Distance between transmitter and receiver in meters
        altitude: Average altitude of transmitter and receiver in meters
        frequency_hz: Carrier frequency in Hz
        band: THz band (1 or 2)
        warn_out_of_range: If True, emit warnings when parameters are outside validated range
    
    Returns:
        Total path loss in dB
    """
    # Validate parameters and warn if out of range
    if warn_out_of_range:
        _validate_parameters(distance, altitude, frequency_hz, band)
    
    # Handle edge case
    if distance <= 0:
        return 0.0
    
    # For very small distances (< 1m), use minimum validated distance
    effective_distance = max(distance, VALID_DISTANCE_MIN)
    
    # Calculate FSPL component
    fspl_db = thz_fspl_db(effective_distance, frequency_hz)
    
    # Calculate absorption loss component
    absorption_db = thz_absorption_loss_db(effective_distance, altitude, frequency_hz, band)
    
    # Total path loss
    total_path_loss_db = fspl_db + absorption_db
    
    return total_path_loss_db


def thz_path_loss_linear(distance: float, altitude: float, frequency_hz: float, band: int = 1,
                         warn_out_of_range: bool = True) -> float:
    """
    Calculate THz path loss as a linear ratio (not in dB).
    
    Parameters:
        distance: Distance between transmitter and receiver in meters
        altitude: Average altitude of transmitter and receiver in meters
        frequency_hz: Carrier frequency in Hz
        band: THz band (1 or 2)
        warn_out_of_range: If True, emit warnings when parameters are outside validated range
    
    Returns:
        Path loss as linear ratio (receive_power / transmit_power)
    """
    path_loss_db = thz_path_loss_db(distance, altitude, frequency_hz, band, warn_out_of_range)
    
    # Convert dB to linear: P_rx/P_tx = 10^(-PL_dB/10)
    path_loss_linear = 10 ** (-path_loss_db / 10)
    
    return path_loss_linear


def _validate_parameters(distance: float, altitude: float, frequency_hz: float, band: int) -> None:
    """
    Validate parameters against the model's validated range and emit warnings.
    """
    coeffs = get_band_coefficients(band)
    
    if distance < VALID_DISTANCE_MIN or distance > VALID_DISTANCE_MAX:
        warnings.warn(
            f"Distance {distance:.1f}m is outside validated range [{VALID_DISTANCE_MIN}-{VALID_DISTANCE_MAX}m]. "
            f"Model accuracy may be reduced.",
            UserWarning
        )
    
    if altitude < VALID_ALTITUDE_MIN or altitude > VALID_ALTITUDE_MAX:
        warnings.warn(
            f"Altitude {altitude:.1f}m is outside validated range [{VALID_ALTITUDE_MIN}-{VALID_ALTITUDE_MAX}m]. "
            f"Model accuracy may be reduced.",
            UserWarning
        )
    
    freq_min = coeffs['freq_min']
    freq_max = coeffs['freq_max']
    if frequency_hz < freq_min or frequency_hz > freq_max:
        warnings.warn(
            f"Frequency {frequency_hz/1e12:.4f} THz is outside Band {band} range "
            f"[{freq_min/1e12:.2f}-{freq_max/1e12:.2f} THz]. Model accuracy may be reduced.",
            UserWarning
        )


def thz_maximum_communication_range(altitude: float, frequency_hz: float, 
                                     transmit_power_w: float, noise_power_w: float,
                                     snr_threshold_db: float, band: int = 1) -> float:
    """
    Calculate the maximum communication range for THz band.
    
    Uses binary search to find the distance where SNR equals the threshold.
    
    Parameters:
        altitude: Altitude of communication in meters
        frequency_hz: Carrier frequency in Hz
        transmit_power_w: Transmit power in Watts
        noise_power_w: Noise power in Watts
        snr_threshold_db: Minimum required SNR in dB
        band: THz band (1 or 2)
    
    Returns:
        Maximum communication range in meters
    """
    # Binary search for maximum range
    low = VALID_DISTANCE_MIN
    high = VALID_DISTANCE_MAX
    tolerance = 0.1  # meters
    
    transmit_power_dbm = 10 * math.log10(transmit_power_w * 1000)
    noise_power_dbm = 10 * math.log10(noise_power_w * 1000)
    
    while high - low > tolerance:
        mid = (low + high) / 2
        path_loss_db = thz_path_loss_db(mid, altitude, frequency_hz, band, warn_out_of_range=False)
        
        # SNR = Tx_power - Path_loss - Noise
        snr_db = transmit_power_dbm - path_loss_db - noise_power_dbm
        
        if snr_db >= snr_threshold_db:
            low = mid
        else:
            high = mid
    
    return low


# =============================================================================
# Utility functions for integration with UavNetSim
# =============================================================================

def get_average_altitude(coords1: tuple, coords2: tuple) -> float:
    """
    Calculate the average altitude between two UAVs.
    
    Parameters:
        coords1: (x, y, z) coordinates of first UAV
        coords2: (x, y, z) coordinates of second UAV
    
    Returns:
        Average altitude in meters
    """
    return (coords1[2] + coords2[2]) / 2


def print_model_info():
    """Print information about the THz path loss model."""
    print("=" * 60)
    print("THz Band Path Loss Model - CORRECTED")
    print("=" * 60)
    print("Based on: Erdem et al., IEEE Comm. Letters, March 2023")
    print("Verified against authors' MATLAB code")
    print()
    print("Valid Ranges:")
    print(f"  Distance: {VALID_DISTANCE_MIN} - {VALID_DISTANCE_MAX} m")
    print(f"  Altitude: {VALID_ALTITUDE_MIN} - {VALID_ALTITUDE_MAX} m")
    print()
    print("Supported Bands:")
    print(f"  Band 1: 0.79 - 0.91 THz (polynomial order: 8)")
    print(f"  Band 2: 0.93 - 0.94 THz (polynomial order: 4)")
    print()
    print("FIX: Polynomial powers are DESCENDING [8,7,6,5,4,3,2,1,0]")
    print("=" * 60)


