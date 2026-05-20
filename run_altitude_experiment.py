#!/usr/bin/env python3
"""
THz Altitude Experiment Runner

This script runs multiple simulations at different altitudes to study
how THz path loss changes with altitude.

The THz model predicts LOWER path loss at HIGHER altitudes because:
- Less atmospheric pressure at higher altitudes
- Lower water vapor concentration
- Reduced molecular absorption

Usage:
    python run_altitude_experiment.py

Output:
    - CSV files for each altitude scenario
    - Comparison plots showing altitude effect on THz path loss
"""

import os
import sys
import time
import shutil
import subprocess
import glob
import csv
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime

# ============================================================================
# EXPERIMENT CONFIGURATION
# ============================================================================

# Altitude scenarios to test (in meters)
# Each scenario will constrain drones to fly around this altitude
ALTITUDE_SCENARIOS = [50, 200, 500, 1000, 2000]

# Altitude band width (drones will fly within ±BAND_WIDTH of target altitude)
ALTITUDE_BAND_WIDTH = 30  # meters

# Simulation time for each scenario (in microseconds)
# Shorter time for faster experiments, longer for more data
SIM_TIME_PER_SCENARIO = 5 * 1e6  # 5 seconds (adjust as needed)

# Number of drones
NUM_DRONES = 5

# Output directory for results
OUTPUT_DIR = "altitude_experiment_results"

# ============================================================================


def create_config_for_altitude(target_altitude, scenario_name):
    """
    Create a temporary config file for a specific altitude scenario.
    """
    config_content = f'''"""
Auto-generated config for altitude experiment
Target Altitude: {target_altitude}m
Scenario: {scenario_name}
"""

import logging
from utils.ieee_802_11 import IeeeStandard

IEEE_802_11 = IeeeStandard().b_802_11

# ======================= DEBUG SETTINGS ======================== #
DEBUG_CHANNEL_MODEL = False  # Disable debug for cleaner runs

# --------------------- simulation parameters --------------------- #
CHANNEL_MODEL = "THz"

# Map dimensions - constrain altitude to target band
MAP_LENGTH = 100   # m
MAP_WIDTH = 100    # m

# Altitude range: target_altitude ± band_width
# This ensures drones fly around the target altitude
MIN_ALTITUDE = max(1, {target_altitude} - {ALTITUDE_BAND_WIDTH})
MAX_ALTITUDE = {target_altitude} + {ALTITUDE_BAND_WIDTH}
MAP_HEIGHT = MAX_ALTITUDE  # Upper bound

SIM_TIME = {int(SIM_TIME_PER_SCENARIO)}  # us
NUMBER_OF_DRONES = {NUM_DRONES}

GRID_RESOLUTION = 7
STATIC_CASE = 0
HETEROGENEOUS = 0
LOGGING_LEVEL = logging.WARNING  # Reduce log spam

# ---------- hardware parameters of drone -----------#
PROFILE_DRAG_COEFFICIENT = 0.012
AIR_DENSITY = 1.225
ROTOR_SOLIDITY = 0.05
ROTOR_DISC_AREA = 0.79
BLADE_ANGULAR_VELOCITY = 400
ROTOR_RADIUS = 0.5
INCREMENTAL_CORRECTION_FACTOR = 0.1
AIRCRAFT_WEIGHT = 100
ROTOR_BLADE_TIP_SPEED = 500
MEAN_ROTOR_VELOCITY = 7.2
FUSELAGE_DRAG_RATIO = 0.3
INITIAL_ENERGY = 20 * 1e3
ENERGY_THRESHOLD = 2000
MAX_QUEUE_SIZE = 200

# ======================= THz CHANNEL PARAMETERS ======================== #
THZ_BAND = 1
THZ_FREQUENCY = 0.79e12  # Hz (0.79 THz)
THZ_TRANSMITTING_POWER = 1.0
THZ_ANTENNA_GAIN = 20
THZ_NOISE_POWER = 1e-12
THZ_SNR_THRESHOLD = 6
THZ_WARN_OUT_OF_RANGE = False

# ======================= STANDARD CHANNEL PARAMETERS =================== #
STANDARD_CARRIER_FREQUENCY = IEEE_802_11['carrier_frequency']
STANDARD_SNR_THRESHOLD = IEEE_802_11['snr_threshold']

# ======================= ACTIVE RADIO PARAMETERS ======================= #
TRANSMITTING_POWER = THZ_TRANSMITTING_POWER * (10 ** (THZ_ANTENNA_GAIN / 10))
CARRIER_FREQUENCY = THZ_FREQUENCY
NOISE_POWER = THZ_NOISE_POWER
SNR_THRESHOLD = THZ_SNR_THRESHOLD
ANTENNA_GAIN = THZ_ANTENNA_GAIN

LIGHT_SPEED = 3e8
RADIO_SWITCHING_TIME = 100

# ---------------------- packet parameters ----------------------- #
VARIABLE_PAYLOAD_LENGTH = 0
AVERAGE_PAYLOAD_LENGTH = 1024 * 8
MAXIMUM_PAYLOAD_VARIATION = 1600
MAX_TTL = NUMBER_OF_DRONES + 1
PACKET_LIFETIME = 10 * 1e6
IP_HEADER_LENGTH = 20 * 8
MAC_HEADER_LENGTH = 14 * 8

# ---------------------- physical layer -------------------------- #
PATH_LOSS_EXPONENT = 2
PLCP_PREAMBLE = 128 + 16
PLCP_HEADER = 8 + 8 + 16 + 16
PHY_HEADER_LENGTH = PLCP_PREAMBLE + PLCP_HEADER
ACK_HEADER_LENGTH = 16 * 8
ACK_PACKET_LENGTH = ACK_HEADER_LENGTH + 14 * 8
HELLO_PACKET_PAYLOAD_LENGTH = 256
HELLO_PACKET_LENGTH = IP_HEADER_LENGTH + MAC_HEADER_LENGTH + PHY_HEADER_LENGTH + HELLO_PACKET_PAYLOAD_LENGTH

GL_ID_DATA_PACKET = 0
GL_ID_HELLO_PACKET = 10000
GL_ID_ACK_PACKET = 20000
GL_ID_VF_PACKET = 30000
GL_ID_GRAD_MESSAGE = 40000

# ------------------ physical layer parameters ------------------- #
BIT_RATE = IEEE_802_11['bit_rate']
BIT_TRANSMISSION_TIME = 1/BIT_RATE * 1e6
BANDWIDTH = IEEE_802_11['bandwidth']
SENSING_RANGE = 100

# --------------------- mac layer parameters --------------------- #
SLOT_DURATION = IEEE_802_11['slot_duration']
SIFS_DURATION = IEEE_802_11['SIFS']
DIFS_DURATION = SIFS_DURATION + (2 * SLOT_DURATION)
CW_MIN = 31
ACK_TIMEOUT = ACK_PACKET_LENGTH / BIT_RATE * 1e6 + SIFS_DURATION + 50
MAX_RETRANSMISSION_ATTEMPT = 5

def print_channel_config():
    print(f"Altitude Experiment - Target: {target_altitude}m")
    print(f"Altitude Range: {{MIN_ALTITUDE}}m - {{MAX_ALTITUDE}}m")

# Minimal startup message
print(f"\\n[CONFIG] Altitude Experiment: {target_altitude}m (±{ALTITUDE_BAND_WIDTH}m)")
'''
    return config_content


def create_start_coords_for_altitude(min_alt, max_alt):
    """
    Create a modified start_coords.py that constrains initial altitude.
    """
    content = f'''import math
import random
from utils import config

def get_random_start_point_3d(sim_seed):
    """Generate start positions with constrained altitude range."""
    start_positions = []
    min_altitude = {min_alt}
    max_altitude = {max_alt}
    
    for i in range(config.NUMBER_OF_DRONES):
        random.seed(sim_seed + i)
        position_x = random.uniform(1, config.MAP_LENGTH - 1)
        position_y = random.uniform(1, config.MAP_WIDTH - 1)
        # Constrain altitude to target range
        position_z = random.uniform(min_altitude, max_altitude)
        
        start_positions.append(tuple([position_x, position_y, position_z]))
    
    return start_positions

def get_customized_start_point_3d():
    start_positions = []
    for i in range(config.NUMBER_OF_DRONES):
        input_str = input('Please input the coordinates of drone, e.g., 10, 20, 1')
        position_x, position_y, position_z = map(float, input_str.split(','))
        start_positions.append(tuple([position_x, position_y, position_z]))
    return start_positions

def get_regular_start_point_3d(sim_seed):
    start_positions = []
    distance = 50
    cols = math.ceil(math.sqrt(config.NUMBER_OF_DRONES))
    for i in range(config.NUMBER_OF_DRONES):
        row = i // cols
        col = i % cols
        x = col * distance + 10
        y = row * distance + 10
        z = ({min_alt} + {max_alt}) / 2  # Middle of altitude range
        start_positions.append((x, y, z))
    return start_positions
'''
    return content


def create_gauss_markov_for_altitude(min_alt, max_alt):
    """
    Create a modified gauss_markov_3d.py that constrains altitude movement.
    """
    content = f'''import random
import math
import numpy as np
from utils import config
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D


class GaussMarkov3D:
    """
    3-D Gauss-Markov Mobility Model - Modified for altitude experiment
    Constrains drones to fly within specified altitude band.
    """

    def __init__(self, drone):
        self.model_identifier = 'GaussMarkov'
        self.my_drone = drone
        self.rng_mobility = random.Random(self.my_drone.identifier + self.my_drone.simulator.seed + 1)

        self.position_update_interval = 1*1e5  # 0.1s
        self.direction_update_interval = 5*1e5  # 0.5s
        self.alpha = 0.85
        self.move_counter = 1

        self.b1 = 1
        self.b2 = 1
        self.b3 = 1

        self.min_x = 0
        self.max_x = config.MAP_LENGTH

        self.min_y = 0
        self.max_y = config.MAP_WIDTH

        # ALTITUDE CONSTRAINT FOR EXPERIMENT
        self.min_z = {min_alt}
        self.max_z = {max_alt}

        self.my_drone.simulator.env.process(self.mobility_update(self.my_drone))
        self.trajectory = []
        # Disable trajectory plotting for batch runs
        # self.my_drone.simulator.env.process(self.show_trajectory())

    def mobility_update(self, drone):
        while True:
            env = drone.simulator.env
            drone_id = drone.identifier
            cur_position = drone.coords
            cur_velocity = drone.velocity
            cur_direction = drone.direction
            cur_pitch = drone.pitch
            velocity_mean = drone.velocity_mean
            direction_mean = drone.direction_mean
            pitch_mean = drone.pitch_mean

            if config.STATIC_CASE == 0:
                next_position_x = cur_position[0] + cur_velocity[0] * self.position_update_interval / 1e6
                next_position_y = cur_position[1] + cur_velocity[1] * self.position_update_interval / 1e6
                next_position_z = cur_position[2] + cur_velocity[2] * self.position_update_interval / 1e6
            else:
                next_position_x = cur_position[0]
                next_position_y = cur_position[1]
                next_position_z = cur_position[2]

            cur_speed = ((cur_velocity[0] ** 2) + (cur_velocity[1] ** 2) + (cur_velocity[2] ** 2)) ** 0.5

            if env.now % self.direction_update_interval == 0:
                self.move_counter += 1
                alpha2 = 1.0 - self.alpha
                alpha3 = math.sqrt(1.0 - self.alpha * self.alpha)

                next_speed = (self.alpha * cur_speed + alpha2 * velocity_mean +
                              alpha3 * self.rng_mobility.normalvariate(0, 1))

                next_direction = (self.alpha * cur_direction + alpha2 * direction_mean +
                                  alpha3 * self.rng_mobility.normalvariate(0, 1))

                next_pitch = (self.alpha * cur_pitch + alpha2 * pitch_mean +
                              alpha3 * self.rng_mobility.normalvariate(0, 1))

                next_velocity_x = next_speed * math.cos(next_direction) * math.cos(next_pitch)
                next_velocity_y = next_speed * math.sin(next_direction) * math.cos(next_pitch)
                next_velocity_z = next_speed * math.sin(next_pitch)

                next_position = [next_position_x, next_position_y, next_position_z]

                if drone_id == 1:
                    self.trajectory.append(next_position)

                next_velocity = [next_velocity_x, next_velocity_y, next_velocity_z]
            else:
                next_position = [next_position_x, next_position_y, next_position_z]
                next_direction = cur_direction
                next_pitch = cur_pitch
                next_velocity = cur_velocity
                next_speed = ((cur_velocity[0] ** 2) + (cur_velocity[1] ** 2) + (cur_velocity[2] ** 2)) ** 0.5

            next_position, next_velocity, next_direction, next_pitch, direction_mean, pitch_mean = \\
                self.boundary_test(next_position, next_velocity, direction_mean, pitch_mean)

            drone.coords = next_position
            drone.direction = next_direction
            drone.pitch = next_pitch
            drone.velocity = next_velocity
            drone.velocity_mean = velocity_mean
            drone.direction_mean = direction_mean
            drone.pitch_mean = pitch_mean

            yield env.timeout(self.position_update_interval)
            energy_consumption = (self.position_update_interval / 1e6) * drone.energy_model.power_consumption(drone.speed)
            drone.residual_energy -= energy_consumption

    def show_trajectory(self):
        x = []
        y = []
        z = []
        yield self.my_drone.simulator.env.timeout(config.SIM_TIME-1)
        if self.my_drone.identifier == 1:
            for i in range(len(self.trajectory)):
                x.append(self.trajectory[i][0])
                y.append(self.trajectory[i][1])
                z.append(self.trajectory[i][2])

            plt.figure()
            ax = plt.axes(projection='3d')
            ax.set_xlim(self.min_x, self.max_x)
            ax.set_ylim(self.min_y, self.max_y)
            ax.set_zlim(self.min_z, self.max_z)

            x = np.array(x)
            y = np.array(y)
            z = np.array(z)

            ax.plot(x, y, z)
            ax.set_xlabel('X (m)')
            ax.set_ylabel('Y (m)')
            ax.set_zlabel('Z (m)')
            plt.show()

    def boundary_test(self, next_position, next_velocity, direction_mean, pitch_mean):
        if next_position[0] < self.min_x + self.b1 or next_position[0] > self.max_x - self.b1:
            next_velocity[0] = -next_velocity[0]
            direction_mean = np.pi - direction_mean
        if next_position[1] < self.min_y + self.b2 or next_position[1] > self.max_y - self.b2:
            next_velocity[1] = -next_velocity[1]
            direction_mean = -direction_mean
        if next_position[2] < self.min_z + self.b3 or next_position[2] > self.max_z - self.b3:
            next_velocity[2] = -next_velocity[2]
            pitch_mean = -pitch_mean

        next_position[0] = max(self.min_x + self.b1, min(next_position[0], self.max_x - self.b1))
        next_position[1] = max(self.min_y + self.b2, min(next_position[1], self.max_y - self.b2))
        next_position[2] = max(self.min_z + self.b3, min(next_position[2], self.max_z - self.b3))

        next_direction = direction_mean
        next_pitch = pitch_mean

        return next_position, next_velocity, next_direction, next_pitch, direction_mean, pitch_mean
'''
    return content


def backup_files():
    """Backup original config and mobility files."""
    files_to_backup = [
        'utils/config.py',
        'mobility/start_coords.py',
        'mobility/gauss_markov_3d.py'
    ]
    
    backup_dir = 'backup_original'
    os.makedirs(backup_dir, exist_ok=True)
    
    for f in files_to_backup:
        if os.path.exists(f):
            dest = os.path.join(backup_dir, f.replace('/', '_'))
            shutil.copy2(f, dest)
            print(f"  Backed up: {f}")
    
    return backup_dir


def restore_files(backup_dir):
    """Restore original files from backup."""
    restores = [
        ('utils_config.py', 'utils/config.py'),
        ('mobility_start_coords.py', 'mobility/start_coords.py'),
        ('mobility_gauss_markov_3d.py', 'mobility/gauss_markov_3d.py')
    ]
    
    for backup_name, original_path in restores:
        backup_path = os.path.join(backup_dir, backup_name)
        if os.path.exists(backup_path):
            shutil.copy2(backup_path, original_path)
            print(f"  Restored: {original_path}")


def run_single_scenario(altitude, scenario_num, output_dir):
    """
    Run a single altitude scenario.
    Returns the path to the generated log file.
    """
    scenario_name = f"scenario{scenario_num}_altitude_{altitude}m"
    print(f"\n{'='*60}")
    print(f"  Running: {scenario_name}")
    print(f"{'='*60}")
    
    # Calculate altitude bounds
    min_alt = max(1, altitude - ALTITUDE_BAND_WIDTH)
    max_alt = altitude + ALTITUDE_BAND_WIDTH
    
    # Write modified config
    config_content = create_config_for_altitude(altitude, scenario_name)
    with open('utils/config.py', 'w') as f:
        f.write(config_content)
    
    # Write modified start_coords
    start_coords_content = create_start_coords_for_altitude(min_alt, max_alt)
    with open('mobility/start_coords.py', 'w') as f:
        f.write(start_coords_content)
    
    # Write modified gauss_markov
    gauss_markov_content = create_gauss_markov_for_altitude(min_alt, max_alt)
    with open('mobility/gauss_markov_3d.py', 'w') as f:
        f.write(gauss_markov_content)
    
    # Run simulation
    print(f"  Altitude range: {min_alt}m - {max_alt}m")
    print(f"  Running simulation...")
    
    start_time = time.time()
    
    # Run main.py
    try:
        result = subprocess.run(
            [sys.executable, 'main.py'],
            capture_output=True,
            text=True,
            timeout=300  # 5 minute timeout
        )
        
        elapsed = time.time() - start_time
        print(f"  Completed in {elapsed:.1f}s")
        
        if result.returncode != 0:
            print(f"  Warning: Simulation returned code {result.returncode}")
            if result.stderr:
                print(f"  Error: {result.stderr[:200]}")
        
    except subprocess.TimeoutExpired:
        print(f"  Warning: Simulation timed out!")
        return None
    except Exception as e:
        print(f"  Error running simulation: {e}")
        return None
    
    # Find the generated log file (most recent)
    log_files = glob.glob('thz_channel_log_*.csv')
    if not log_files:
        print(f"  Warning: No log file generated!")
        return None
    
    latest_log = max(log_files, key=os.path.getctime)
    
    # Rename and move to output directory
    output_file = os.path.join(output_dir, f"{scenario_name}.csv")
    shutil.move(latest_log, output_file)
    print(f"  Saved: {output_file}")
    
    return output_file


def load_scenario_data(csv_file):
    """Load data from a scenario CSV file."""
    data = []
    try:
        with open(csv_file, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                data.append({
                    'distance': float(row['distance']),
                    'altitude': float(row['altitude']),
                    'path_loss_db': float(row['path_loss_db']),
                    'frequency': float(row['frequency'])
                })
    except Exception as e:
        print(f"Error loading {csv_file}: {e}")
    return data


def create_comparison_plots(scenario_files, output_dir):
    """
    Create comparison plots showing altitude effect on THz path loss.
    """
    print(f"\n{'='*60}")
    print("  Creating Comparison Plots")
    print(f"{'='*60}")
    
    # Load all scenario data
    all_data = {}
    for altitude, csv_file in scenario_files.items():
        if csv_file and os.path.exists(csv_file):
            data = load_scenario_data(csv_file)
            if data:
                all_data[altitude] = data
                print(f"  Loaded {len(data)} records for {altitude}m altitude")
    
    if len(all_data) < 2:
        print("  Need at least 2 scenarios with data to create comparison plots!")
        return
    
    # Set up the figure
    fig = plt.figure(figsize=(18, 12))
    fig.suptitle('THz Channel Path Loss vs Altitude - Simulation Results', 
                 fontsize=16, fontweight='bold')
    
    # Color map for different altitudes
    colors = plt.cm.viridis(np.linspace(0, 1, len(all_data)))
    
    # ===== Plot 1: Path Loss vs Distance for each altitude =====
    ax1 = fig.add_subplot(2, 2, 1)
    
    for (altitude, data), color in zip(sorted(all_data.items()), colors):
        distances = [d['distance'] for d in data]
        path_losses = [d['path_loss_db'] for d in data]
        ax1.scatter(distances, path_losses, alpha=0.4, s=15, color=color, 
                   label=f'{altitude}m')
    
    ax1.set_xlabel('Distance (m)', fontsize=12)
    ax1.set_ylabel('Path Loss (dB)', fontsize=12)
    ax1.set_title('(a) Path Loss vs Distance at Different Altitudes', fontsize=12)
    ax1.legend(title='Altitude', loc='lower right')
    ax1.grid(True, alpha=0.3)
    
    # ===== Plot 2: Mean Path Loss vs Altitude (binned by distance) =====
    ax2 = fig.add_subplot(2, 2, 2)
    
    distance_bins = [(10, 30), (30, 50), (50, 70), (70, 100)]
    bin_colors = ['#2ecc71', '#3498db', '#9b59b6', '#e74c3c']
    
    for (d_min, d_max), bcolor in zip(distance_bins, bin_colors):
        altitudes = []
        mean_losses = []
        std_losses = []
        
        for altitude, data in sorted(all_data.items()):
            # Filter data for this distance bin
            filtered = [d['path_loss_db'] for d in data 
                       if d_min <= d['distance'] < d_max]
            if filtered:
                altitudes.append(altitude)
                mean_losses.append(np.mean(filtered))
                std_losses.append(np.std(filtered))
        
        if altitudes:
            ax2.errorbar(altitudes, mean_losses, yerr=std_losses, 
                        marker='o', markersize=8, capsize=5, capthick=2,
                        label=f'd={d_min}-{d_max}m', color=bcolor, linewidth=2)
    
    ax2.set_xlabel('Altitude (m)', fontsize=12)
    ax2.set_ylabel('Mean Path Loss (dB)', fontsize=12)
    ax2.set_title('(b) Mean Path Loss vs Altitude (by distance bin)', fontsize=12)
    ax2.legend(loc='upper right')
    ax2.grid(True, alpha=0.3)
    
    # ===== Plot 3: Box plot of path losses by altitude =====
    ax3 = fig.add_subplot(2, 2, 3)
    
    box_data = []
    box_labels = []
    for altitude in sorted(all_data.keys()):
        path_losses = [d['path_loss_db'] for d in all_data[altitude]]
        box_data.append(path_losses)
        box_labels.append(f'{altitude}m')
    
    bp = ax3.boxplot(box_data, labels=box_labels, patch_artist=True)
    for patch, color in zip(bp['boxes'], colors):
        patch.set_facecolor(color)
        patch.set_alpha(0.7)
    
    ax3.set_xlabel('Altitude', fontsize=12)
    ax3.set_ylabel('Path Loss (dB)', fontsize=12)
    ax3.set_title('(c) Path Loss Distribution by Altitude', fontsize=12)
    ax3.grid(True, alpha=0.3, axis='y')
    
    # ===== Plot 4: Path loss reduction with altitude =====
    ax4 = fig.add_subplot(2, 2, 4)
    
    # Calculate mean path loss for fixed distance range
    fixed_distance_range = (40, 60)  # 40-60m distance
    
    altitudes = []
    mean_losses = []
    
    for altitude in sorted(all_data.keys()):
        filtered = [d['path_loss_db'] for d in all_data[altitude] 
                   if fixed_distance_range[0] <= d['distance'] < fixed_distance_range[1]]
        if filtered:
            altitudes.append(altitude)
            mean_losses.append(np.mean(filtered))
    
    if len(altitudes) >= 2:
        ax4.plot(altitudes, mean_losses, 'bo-', markersize=10, linewidth=2)
        ax4.fill_between(altitudes, mean_losses, alpha=0.3)
        
        # Add trend line
        z = np.polyfit(altitudes, mean_losses, 1)
        p = np.poly1d(z)
        ax4.plot(altitudes, p(altitudes), 'r--', linewidth=2, 
                label=f'Trend: {z[0]:.4f} dB/m')
        
        # Calculate reduction
        if mean_losses[0] > mean_losses[-1]:
            reduction = mean_losses[0] - mean_losses[-1]
            ax4.annotate(f'Total reduction:\n{reduction:.1f} dB', 
                        xy=(altitudes[-1], mean_losses[-1]),
                        xytext=(altitudes[-1]*0.7, mean_losses[-1]+5),
                        fontsize=10,
                        arrowprops=dict(arrowstyle='->', color='green'))
    
    ax4.set_xlabel('Altitude (m)', fontsize=12)
    ax4.set_ylabel('Mean Path Loss (dB)', fontsize=12)
    ax4.set_title(f'(d) Path Loss vs Altitude (d={fixed_distance_range[0]}-{fixed_distance_range[1]}m)', 
                  fontsize=12)
    ax4.legend(loc='upper right')
    ax4.grid(True, alpha=0.3)
    
    plt.tight_layout(rect=[0, 0.03, 1, 0.95])
    
    # Save figure
    output_file = os.path.join(output_dir, 'altitude_comparison.png')
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"\n  Saved: {output_file}")
    
    # ===== Create additional detailed plot =====
    create_detailed_absorption_plot(all_data, output_dir)
    
    return output_file


def create_detailed_absorption_plot(all_data, output_dir):
    """
    Create a detailed plot showing the altitude effect on molecular absorption.
    """
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    fig.suptitle('THz Molecular Absorption vs Altitude', fontsize=14, fontweight='bold')
    
    # ===== (a) Normalized path loss (remove spreading loss) =====
    ax1 = axes[0]
    
    colors = plt.cm.plasma(np.linspace(0, 1, len(all_data)))
    
    for (altitude, data), color in zip(sorted(all_data.items()), colors):
        distances = np.array([d['distance'] for d in data])
        path_losses = np.array([d['path_loss_db'] for d in data])
        
        # Calculate and subtract free space path loss
        # FSPL = 20*log10(4*pi*d*f/c)
        freq = data[0]['frequency']
        c = 3e8
        fspl = 20 * np.log10(4 * np.pi * distances * freq / c)
        
        # Absorption = Total - FSPL
        absorption = path_losses - fspl
        
        ax1.scatter(distances, absorption, alpha=0.4, s=15, color=color,
                   label=f'{altitude}m')
    
    ax1.set_xlabel('Distance (m)', fontsize=12)
    ax1.set_ylabel('Molecular Absorption (dB)', fontsize=12)
    ax1.set_title('(a) Absorption Component (Total - FSPL)', fontsize=12)
    ax1.legend(title='Altitude', loc='upper left')
    ax1.grid(True, alpha=0.3)
    
    # ===== (b) Absorption per meter vs altitude =====
    ax2 = axes[1]
    
    altitudes = []
    absorption_per_meter = []
    
    for altitude in sorted(all_data.keys()):
        data = all_data[altitude]
        distances = np.array([d['distance'] for d in data])
        path_losses = np.array([d['path_loss_db'] for d in data])
        freq = data[0]['frequency']
        c = 3e8
        
        # Calculate absorption
        fspl = 20 * np.log10(4 * np.pi * distances * freq / c)
        absorption = path_losses - fspl
        
        # Calculate absorption per meter (slope)
        valid = distances > 10  # Avoid very short distances
        if np.sum(valid) > 10:
            z = np.polyfit(distances[valid], absorption[valid], 1)
            altitudes.append(altitude)
            absorption_per_meter.append(z[0])  # Slope = dB per meter
    
    if altitudes:
        ax2.bar(range(len(altitudes)), absorption_per_meter, color='steelblue', 
               edgecolor='black', alpha=0.7)
        ax2.set_xticks(range(len(altitudes)))
        ax2.set_xticklabels([f'{a}m' for a in altitudes])
        ax2.set_xlabel('Altitude', fontsize=12)
        ax2.set_ylabel('Absorption Rate (dB/m)', fontsize=12)
        ax2.set_title('(b) Absorption Rate vs Altitude', fontsize=12)
        ax2.grid(True, alpha=0.3, axis='y')
        
        # Add values on bars
        for i, v in enumerate(absorption_per_meter):
            ax2.text(i, v + 0.001, f'{v:.4f}', ha='center', fontsize=9)
    
    plt.tight_layout()
    
    output_file = os.path.join(output_dir, 'absorption_analysis.png')
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  Saved: {output_file}")


def print_summary(scenario_files, all_data):
    """Print summary statistics."""
    print(f"\n{'='*60}")
    print("  EXPERIMENT SUMMARY")
    print(f"{'='*60}")
    
    print(f"\n  {'Altitude':<12} {'Records':<10} {'Mean PL (dB)':<15} {'Std (dB)':<10}")
    print(f"  {'-'*47}")
    
    for altitude in sorted(all_data.keys()):
        data = all_data[altitude]
        path_losses = [d['path_loss_db'] for d in data]
        print(f"  {altitude}m{'':<8} {len(data):<10} {np.mean(path_losses):<15.2f} {np.std(path_losses):<10.2f}")
    
    # Check if higher altitude has lower path loss
    altitudes = sorted(all_data.keys())
    if len(altitudes) >= 2:
        low_alt_pl = np.mean([d['path_loss_db'] for d in all_data[altitudes[0]]])
        high_alt_pl = np.mean([d['path_loss_db'] for d in all_data[altitudes[-1]]])
        
        print(f"\n  Key Finding:")
        if high_alt_pl < low_alt_pl:
            print(f"  ✓ Path loss DECREASES with altitude (as expected for THz)")
            print(f"    {altitudes[0]}m: {low_alt_pl:.1f} dB  →  {altitudes[-1]}m: {high_alt_pl:.1f} dB")
            print(f"    Reduction: {low_alt_pl - high_alt_pl:.1f} dB")
        else:
            print(f"  ✗ Unexpected: Path loss increased with altitude")
            print(f"    Check simulation parameters and model")
    
    print(f"\n{'='*60}\n")


def main():
    """Main experiment runner."""
    print("\n" + "="*60)
    print("  THz ALTITUDE EXPERIMENT")
    print("  Studying path loss variation with altitude")
    print("="*60)
    
    print(f"\n  Scenarios: {ALTITUDE_SCENARIOS}")
    print(f"  Altitude band: ±{ALTITUDE_BAND_WIDTH}m")
    print(f"  Simulation time: {SIM_TIME_PER_SCENARIO/1e6:.1f}s per scenario")
    print(f"  Number of drones: {NUM_DRONES}")
    
    # Create output directory
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = f"{OUTPUT_DIR}_{timestamp}"
    os.makedirs(output_dir, exist_ok=True)
    print(f"\n  Output directory: {output_dir}")
    
    # Backup original files
    print("\n  Backing up original files...")
    backup_dir = backup_files()
    
    # Run scenarios
    scenario_files = {}
    try:
        for i, altitude in enumerate(ALTITUDE_SCENARIOS, 1):
            csv_file = run_single_scenario(altitude, i, output_dir)
            scenario_files[altitude] = csv_file
            
            # Small delay between runs
            time.sleep(1)
    
    except KeyboardInterrupt:
        print("\n\n  Experiment interrupted by user!")
    
    finally:
        # Always restore original files
        print("\n  Restoring original files...")
        restore_files(backup_dir)
        
        # Clean up backup
        shutil.rmtree(backup_dir, ignore_errors=True)
    
    # Load all data for summary
    all_data = {}
    for altitude, csv_file in scenario_files.items():
        if csv_file and os.path.exists(csv_file):
            data = load_scenario_data(csv_file)
            if data:
                all_data[altitude] = data
    
    # Create comparison plots
    if all_data:
        create_comparison_plots(scenario_files, output_dir)
        print_summary(scenario_files, all_data)
    else:
        print("\n  No data collected - cannot create plots!")
    
    print(f"  Results saved to: {output_dir}/")
    print("\nDone!")


if __name__ == "__main__":
    main()

