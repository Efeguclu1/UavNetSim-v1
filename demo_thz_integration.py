#!/usr/bin/env python3
"""
Demo script to verify THz channel model integration with UavNetSim

This script creates mock drones and tests the path loss calculations
to verify the THz implementation is working correctly.

Run this script to verify your installation:
    python demo_thz_integration.py
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 70)
print("  THz Channel Model Integration Test for UavNetSim")
print("=" * 70)

# Import config first to see the debug message
print("\n1. Loading configuration...")
from utils import config

print(f"\n2. Current settings:")
print(f"   - CHANNEL_MODEL: {config.CHANNEL_MODEL}")
print(f"   - DEBUG_CHANNEL_MODEL: {config.DEBUG_CHANNEL_MODEL}")

# Create a simple mock drone class for testing
class MockDrone:
    """Simple mock drone for testing path loss calculations"""
    def __init__(self, drone_id, x, y, z):
        self.identifier = drone_id
        self.coords = (x, y, z)
    
    def __repr__(self):
        return f"Drone({self.identifier}, coords={self.coords})"

print("\n3. Creating test drones...")
# Create drones at different positions
drone1 = MockDrone(0, 0, 0, 50)      # Drone at origin, 50m altitude
drone2 = MockDrone(1, 30, 0, 50)     # 30m away, same altitude
drone3 = MockDrone(2, 50, 50, 60)    # ~70m away, 10m higher
drone4 = MockDrone(3, 10, 10, 100)   # Close but higher altitude

print(f"   - {drone1}")
print(f"   - {drone2}")
print(f"   - {drone3}")
print(f"   - {drone4}")

print("\n4. Testing path loss calculations...")
print("-" * 70)

from phy.large_scale_fading import general_path_loss, get_path_loss_db
from utils.util_function import euclidean_distance_3d
import math

# Temporarily disable debug for cleaner output during batch testing
original_debug = config.DEBUG_CHANNEL_MODEL
config.DEBUG_CHANNEL_MODEL = False

# Test pairs
test_pairs = [
    (drone1, drone2, "30m horizontal"),
    (drone1, drone3, "~70m diagonal"),
    (drone1, drone4, "~52m, altitude diff"),
    (drone2, drone3, "~54m"),
]

print(f"\n{'Link':<25} {'Distance':<12} {'Path Loss':<15} {'Rx Power':<15}")
print("-" * 70)

tx_power_dbm = 10 * math.log10(config.TRANSMITTING_POWER * 1000)
noise_dbm = 10 * math.log10(config.NOISE_POWER * 1000)

for tx, rx, description in test_pairs:
    distance = euclidean_distance_3d(tx.coords, rx.coords)
    pl_linear = general_path_loss(rx, tx)
    pl_db = -10 * math.log10(pl_linear) if pl_linear > 0 else float('inf')
    rx_power_dbm = tx_power_dbm - pl_db
    snr = rx_power_dbm - noise_dbm
    status = "✓" if snr >= config.SNR_THRESHOLD else "✗"
    
    print(f"D{tx.identifier}->D{rx.identifier} ({description:<15}) "
          f"{distance:>6.1f}m    {pl_db:>8.1f} dB    {rx_power_dbm:>8.1f} dBm  SNR:{snr:>6.1f}dB {status}")

# Restore debug setting
config.DEBUG_CHANNEL_MODEL = original_debug

print("-" * 70)
print(f"\nLink Budget Summary:")
print(f"  Tx Power: {tx_power_dbm:.1f} dBm")
print(f"  Noise Floor: {noise_dbm:.1f} dBm")
print(f"  SNR Threshold: {config.SNR_THRESHOLD} dB")
print(f"  Max allowable path loss: {tx_power_dbm - noise_dbm - config.SNR_THRESHOLD:.1f} dB")

if config.CHANNEL_MODEL == "THz":
    print(f"\n  NOTE: THz has high path loss. Consider:")
    print(f"        - Increasing Tx power")
    print(f"        - Using directional antennas (antenna gain)")
    print(f"        - Operating at higher altitudes")

print("\n5. Testing with DEBUG enabled (single link)...")
print("-" * 70)
config.DEBUG_CHANNEL_MODEL = True
_ = general_path_loss(drone2, drone1)  # This will print debug info
config.DEBUG_CHANNEL_MODEL = original_debug

print("\n" + "=" * 70)
print("  Integration test completed!")
print("  " + ("✓ THz model is active" if config.CHANNEL_MODEL == "THz" else "✓ Standard model is active"))
print("=" * 70)

# Provide instructions for switching models
print("\n" + "-" * 70)
print("HOW TO SWITCH CHANNEL MODELS:")
print("-" * 70)
print("1. Open utils/config.py")
print("2. Find the line: CHANNEL_MODEL = \"THz\"  (near the top)")
print("3. Change to: CHANNEL_MODEL = \"standard\"  for 2.4 GHz")
print("4. Or keep as: CHANNEL_MODEL = \"THz\"      for THz band")
print("-" * 70)
