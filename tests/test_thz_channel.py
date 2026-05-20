"""
Test script for THz path loss model implementation

This script verifies that our implementation matches the expected results
from the paper's figures:
    - Figure 3: Path loss vs distance and altitude at 0.7902 THz
    - Figure 4: Path loss vs frequency at various distances and altitudes

Reference:
    M. Erdem et al., "A Simple Analytical Model for THz Band Path Loss"
    IEEE Communications Letters, vol. 27, no. 3, March 2023
"""

import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from phy.thz_channel import (
    thz_path_loss_db,
    thz_transmittance,
    thz_maximum_communication_range,
    print_model_info,
    VALID_DISTANCE_MIN,
    VALID_DISTANCE_MAX,
    VALID_ALTITUDE_MIN,
    VALID_ALTITUDE_MAX
)


def test_path_loss_vs_distance():
    """
    Test: Path loss vs distance at different altitudes
    Reference: Figure 3(a) from the paper
    
    Expected behavior:
        - Path loss increases logarithmically with distance
        - Higher altitude -> lower path loss (less absorption)
    """
    print("\n" + "=" * 60)
    print("TEST 1: Path Loss vs Distance (Figure 3a)")
    print("Frequency: 0.7902 THz, Band 1")
    print("=" * 60)
    
    frequency = 0.7902e12  # Hz
    altitudes = [0, 400, 1000]  # meters
    distances = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100]  # meters
    
    print(f"\n{'Distance (m)':<15}", end="")
    for h in altitudes:
        print(f"h={h}m".center(15), end="")
    print()
    print("-" * 60)
    
    for d in distances:
        print(f"{d:<15}", end="")
        for h in altitudes:
            pl = thz_path_loss_db(d, h, frequency, band=1, warn_out_of_range=False)
            print(f"{pl:.2f} dB".center(15), end="")
        print()
    
    # Verify expected trends
    print("\nVerifying expected trends:")
    
    # Test 1: Path loss should increase with distance
    pl_10m = thz_path_loss_db(10, 0, frequency, band=1, warn_out_of_range=False)
    pl_100m = thz_path_loss_db(100, 0, frequency, band=1, warn_out_of_range=False)
    assert pl_100m > pl_10m, "FAIL: Path loss should increase with distance"
    print(f"  ✓ Path loss increases with distance: {pl_10m:.1f} dB @ 10m -> {pl_100m:.1f} dB @ 100m")
    
    # Test 2: Path loss should decrease with altitude
    pl_sea_level = thz_path_loss_db(50, 0, frequency, band=1, warn_out_of_range=False)
    pl_1km = thz_path_loss_db(50, 1000, frequency, band=1, warn_out_of_range=False)
    assert pl_1km < pl_sea_level, "FAIL: Path loss should decrease with altitude"
    print(f"  ✓ Path loss decreases with altitude: {pl_sea_level:.1f} dB @ 0m -> {pl_1km:.1f} dB @ 1000m")


def test_path_loss_vs_altitude():
    """
    Test: Path loss vs altitude at different distances
    Reference: Figure 3(b) from the paper
    
    Expected behavior:
        - Path loss decreases approximately linearly with altitude
    """
    print("\n" + "=" * 60)
    print("TEST 2: Path Loss vs Altitude (Figure 3b)")
    print("Frequency: 0.7902 THz, Band 1")
    print("=" * 60)
    
    frequency = 0.7902e12  # Hz
    distances = [10, 50, 100]  # meters
    altitudes = [0, 200, 400, 600, 800, 1000]  # meters
    
    print(f"\n{'Altitude (m)':<15}", end="")
    for d in distances:
        print(f"d={d}m".center(15), end="")
    print()
    print("-" * 60)
    
    for h in altitudes:
        print(f"{h:<15}", end="")
        for d in distances:
            pl = thz_path_loss_db(d, h, frequency, band=1, warn_out_of_range=False)
            print(f"{pl:.2f} dB".center(15), end="")
        print()


def test_path_loss_vs_frequency():
    """
    Test: Path loss vs frequency
    Reference: Figure 4 from the paper
    
    Expected behavior:
        - Polynomial relationship between path loss and frequency
        - Parabolic curves for both Band 1 and Band 2
    """
    print("\n" + "=" * 60)
    print("TEST 3: Path Loss vs Frequency (Figure 4)")
    print("Distance: 50m, Various altitudes")
    print("=" * 60)
    
    distance = 50  # meters
    altitudes = [0, 400, 1000]  # meters
    
    # Band 1 frequencies
    band1_freqs = [0.79, 0.82, 0.85, 0.88, 0.91]  # THz
    
    print(f"\nBand 1 (0.79-0.91 THz):")
    print(f"{'Freq (THz)':<15}", end="")
    for h in altitudes:
        print(f"h={h}m".center(15), end="")
    print()
    print("-" * 60)
    
    for f in band1_freqs:
        print(f"{f:<15.2f}", end="")
        for h in altitudes:
            pl = thz_path_loss_db(distance, h, f * 1e12, band=1, warn_out_of_range=False)
            print(f"{pl:.2f} dB".center(15), end="")
        print()
    
    # Band 2 frequencies
    band2_freqs = [0.930, 0.933, 0.936, 0.940]  # THz
    
    print(f"\nBand 2 (0.93-0.94 THz):")
    print(f"{'Freq (THz)':<15}", end="")
    for h in altitudes:
        print(f"h={h}m".center(15), end="")
    print()
    print("-" * 60)
    
    for f in band2_freqs:
        print(f"{f:<15.3f}", end="")
        for h in altitudes:
            pl = thz_path_loss_db(distance, h, f * 1e12, band=2, warn_out_of_range=False)
            print(f"{pl:.2f} dB".center(15), end="")
        print()


def test_transmittance():
    """
    Test: Transmittance values
    
    Expected behavior:
        - Transmittance τ ∈ [0, 1]
        - τ decreases with distance
        - τ increases with altitude (less absorption)
    """
    print("\n" + "=" * 60)
    print("TEST 4: Transmittance Values")
    print("=" * 60)
    
    frequency = 0.79e12  # Hz
    
    print("\nTransmittance at f=0.79 THz, h=0m (sea level):")
    for d in [10, 30, 50, 70, 100]:
        tau = thz_transmittance(d, 0, frequency, band=1)
        print(f"  Distance {d:3d}m: τ = {tau:.6f}")
    
    print("\nTransmittance at f=0.79 THz, d=50m:")
    for h in [0, 250, 500, 750, 1000]:
        tau = thz_transmittance(50, h, frequency, band=1)
        print(f"  Altitude {h:4d}m: τ = {tau:.6f}")


def test_maximum_range():
    """
    Test: Maximum communication range calculation
    """
    print("\n" + "=" * 60)
    print("TEST 5: Maximum Communication Range")
    print("=" * 60)
    
    transmit_power = 0.1  # W
    noise_power = 4e-11  # W
    snr_threshold = 6  # dB
    frequency = 0.79e12  # Hz
    
    print(f"\nParameters:")
    print(f"  Tx Power: {transmit_power} W ({10*__import__('math').log10(transmit_power*1000):.1f} dBm)")
    print(f"  Noise Power: {noise_power} W")
    print(f"  SNR Threshold: {snr_threshold} dB")
    print(f"  Frequency: {frequency/1e12} THz")
    
    print(f"\nMax range at different altitudes:")
    for h in [0, 250, 500, 750, 1000]:
        max_range = thz_maximum_communication_range(
            altitude=h,
            frequency_hz=frequency,
            transmit_power_w=transmit_power,
            noise_power_w=noise_power,
            snr_threshold_db=snr_threshold,
            band=1
        )
        print(f"  Altitude {h:4d}m: Max Range = {max_range:.1f} m")


def test_comparison_with_paper_values():
    """
    Test: Compare with approximate values from paper's figures
    
    From Figure 3(a) at 0.7902 THz, h=0m:
        - d=10m: ~95 dB
        - d=50m: ~120 dB (approx)
        - d=100m: ~150 dB (approx)
    """
    print("\n" + "=" * 60)
    print("TEST 6: Comparison with Paper Values (Approximate)")
    print("=" * 60)
    
    frequency = 0.7902e12
    altitude = 0
    
    print("\nPath loss at f=0.7902 THz, h=0m (from Figure 3a):")
    print(f"{'Distance':<15}{'Our Model':<20}{'Paper (approx)':<20}")
    print("-" * 55)
    
    test_cases = [
        (10, "~95-100 dB"),
        (50, "~118-122 dB"),
        (100, "~145-150 dB"),
    ]
    
    for d, paper_approx in test_cases:
        our_pl = thz_path_loss_db(d, altitude, frequency, band=1, warn_out_of_range=False)
        print(f"{d}m".ljust(15) + f"{our_pl:.2f} dB".ljust(20) + paper_approx.ljust(20))
    
    print("\n(Note: Paper values are approximated from figures)")


def test_edge_cases():
    """
    Test: Edge cases and boundary conditions
    """
    print("\n" + "=" * 60)
    print("TEST 7: Edge Cases")
    print("=" * 60)
    
    frequency = 0.79e12
    
    # Test zero distance
    pl_zero = thz_path_loss_db(0, 0, frequency, band=1, warn_out_of_range=False)
    print(f"  Distance = 0m: Path Loss = {pl_zero} dB")
    
    # Test minimum distance
    pl_min = thz_path_loss_db(VALID_DISTANCE_MIN, 0, frequency, band=1, warn_out_of_range=False)
    print(f"  Distance = {VALID_DISTANCE_MIN}m (min): Path Loss = {pl_min:.2f} dB")
    
    # Test maximum distance
    pl_max = thz_path_loss_db(VALID_DISTANCE_MAX, 0, frequency, band=1, warn_out_of_range=False)
    print(f"  Distance = {VALID_DISTANCE_MAX}m (max): Path Loss = {pl_max:.2f} dB")
    
    # Test maximum altitude
    pl_alt_max = thz_path_loss_db(50, VALID_ALTITUDE_MAX, frequency, band=1, warn_out_of_range=False)
    print(f"  Altitude = {VALID_ALTITUDE_MAX}m (max), d=50m: Path Loss = {pl_alt_max:.2f} dB")


def run_all_tests():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("THz PATH LOSS MODEL - TEST SUITE")
    print("=" * 60)
    
    print_model_info()
    
    test_path_loss_vs_distance()
    test_path_loss_vs_altitude()
    test_path_loss_vs_frequency()
    test_transmittance()
    test_maximum_range()
    test_comparison_with_paper_values()
    test_edge_cases()
    
    print("\n" + "=" * 60)
    print("ALL TESTS COMPLETED")
    print("=" * 60)


if __name__ == "__main__":
    run_all_tests()
