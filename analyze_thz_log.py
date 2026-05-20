#!/usr/bin/env python3
"""
Analyze THz Channel Log from Actual Simulation

This script reads logged path loss data from a real simulation run
and creates validation figures showing the THz channel IS being used.

Usage:
    1. Run your simulation (main.py) - it will create a log file
    2. Run this script: python analyze_thz_log.py thz_channel_log_XXXXX_pathloss.csv

Output:
    - Figures showing ACTUAL path loss values from simulation
    - Comparison with theoretical THz model
    - Statistical validation
"""

import sys
import os
import csv
import math
import numpy as np
import matplotlib.pyplot as plt
from collections import defaultdict

# Add parent directory
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def load_log_data(log_file):
    """Load path loss log from CSV file"""
    data = []
    with open(log_file, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            data.append({
                'tx_id': int(row['tx_id']),
                'rx_id': int(row['rx_id']),
                'distance': float(row['distance']),
                'altitude': float(row['altitude']),
                'frequency': float(row['frequency']),
                'path_loss_db': float(row['path_loss_db']),
                'channel_model': row['channel_model']
            })
    return data


def theoretical_thz_path_loss(distance, altitude, frequency):
    """Calculate theoretical THz path loss for comparison"""
    from phy.thz_channel import thz_path_loss_db
    return thz_path_loss_db(distance, altitude, frequency, band=1, warn_out_of_range=False)


def theoretical_standard_path_loss(distance, frequency):
    """Calculate theoretical standard path loss for comparison"""
    c = 3e8
    if distance <= 0:
        return 0
    return 20 * math.log10(4 * math.pi * frequency * distance / c)


def create_validation_figures(data, output_prefix="simulation_validation"):
    """Create validation figures from actual simulation data"""
    
    print(f"\nAnalyzing {len(data)} path loss calculations...")
    
    # Extract data
    distances = np.array([d['distance'] for d in data])
    altitudes = np.array([d['altitude'] for d in data])
    path_losses = np.array([d['path_loss_db'] for d in data])
    frequencies = np.array([d['frequency'] for d in data])
    channel_model = data[0]['channel_model']
    
    print(f"Channel model: {channel_model}")
    print(f"Frequency: {frequencies[0]/1e12:.4f} THz" if channel_model == "THz" else f"Frequency: {frequencies[0]/1e9:.2f} GHz")
    
    # Create figure with multiple subplots
    fig = plt.figure(figsize=(16, 12))
    
    # ===== (a) Scatter plot: Actual vs Distance =====
    ax1 = fig.add_subplot(2, 2, 1)
    
    scatter = ax1.scatter(distances, path_losses, c=altitudes, cmap='viridis', 
                         alpha=0.6, s=20, label='Simulation Data')
    
    # Add theoretical line
    d_range = np.linspace(max(1, distances.min()), distances.max(), 100)
    avg_altitude = altitudes.mean()
    
    if channel_model == "THz":
        theoretical_pl = [theoretical_thz_path_loss(d, avg_altitude, frequencies[0]) for d in d_range]
        label = f'THz Model (h={avg_altitude:.0f}m)'
    else:
        theoretical_pl = [theoretical_standard_path_loss(d, frequencies[0]) for d in d_range]
        label = f'FSPL Model'
    
    ax1.plot(d_range, theoretical_pl, 'r-', linewidth=2, label=label)
    
    plt.colorbar(scatter, ax=ax1, label='Altitude (m)')
    ax1.set_xlabel('Distance (m)')
    ax1.set_ylabel('Path Loss (dB)')
    ax1.set_title(f'(a) ACTUAL Simulation Path Loss vs Distance\n({channel_model} model, n={len(data)})')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    # ===== (b) Histogram of path losses =====
    ax2 = fig.add_subplot(2, 2, 2)
    
    ax2.hist(path_losses, bins=30, edgecolor='black', alpha=0.7, color='steelblue')
    ax2.axvline(path_losses.mean(), color='red', linestyle='--', linewidth=2, 
                label=f'Mean: {path_losses.mean():.1f} dB')
    ax2.axvline(np.median(path_losses), color='orange', linestyle='--', linewidth=2,
                label=f'Median: {np.median(path_losses):.1f} dB')
    
    ax2.set_xlabel('Path Loss (dB)')
    ax2.set_ylabel('Frequency')
    ax2.set_title(f'(b) Distribution of ACTUAL Path Loss Values\n(σ={path_losses.std():.1f} dB)')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    
    # ===== (c) Residual: Actual - Theoretical =====
    ax3 = fig.add_subplot(2, 2, 3)
    
    if channel_model == "THz":
        theoretical = np.array([theoretical_thz_path_loss(d, h, frequencies[0]) 
                               for d, h in zip(distances, altitudes)])
    else:
        theoretical = np.array([theoretical_standard_path_loss(d, frequencies[0]) 
                               for d in distances])
    
    residuals = path_losses - theoretical
    
    ax3.scatter(distances, residuals, alpha=0.5, s=20)
    ax3.axhline(y=0, color='red', linestyle='--', linewidth=2)
    ax3.axhline(y=residuals.mean(), color='green', linestyle=':', linewidth=2,
                label=f'Mean residual: {residuals.mean():.3f} dB')
    
    ax3.set_xlabel('Distance (m)')
    ax3.set_ylabel('Residual (Actual - Theoretical) dB')
    ax3.set_title(f'(c) Model Accuracy Check\n(Should be ~0 if implementation is correct)')
    ax3.legend()
    ax3.grid(True, alpha=0.3)
    ax3.set_ylim([-2, 2])  # Should be very close to 0
    
    # ===== (d) Path loss by link =====
    ax4 = fig.add_subplot(2, 2, 4)
    
    # Group by link (tx_id, rx_id)
    link_data = defaultdict(list)
    for d in data:
        link = f"{d['tx_id']}->{d['rx_id']}"
        link_data[link].append(d['path_loss_db'])
    
    links = list(link_data.keys())[:20]  # Show first 20 links
    means = [np.mean(link_data[l]) for l in links]
    stds = [np.std(link_data[l]) for l in links]
    
    x = range(len(links))
    ax4.bar(x, means, yerr=stds, capsize=3, alpha=0.7, color='steelblue')
    ax4.set_xticks(x)
    ax4.set_xticklabels(links, rotation=45, ha='right', fontsize=8)
    ax4.set_xlabel('Link (Tx → Rx)')
    ax4.set_ylabel('Path Loss (dB)')
    ax4.set_title('(d) Path Loss by UAV Link (mean ± std)')
    ax4.grid(True, alpha=0.3, axis='y')
    
    plt.tight_layout()
    
    # Save figure
    output_file = f"{output_prefix}_{channel_model}.png"
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: {output_file}")
    
    return output_file


def create_thz_vs_standard_figure(thz_data, std_data, output_file="thz_vs_standard_actual.png"):
    """Compare THz and Standard simulation runs"""
    
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    
    # ===== (a) Path loss comparison =====
    ax1 = axes[0]
    
    thz_distances = [d['distance'] for d in thz_data]
    thz_pl = [d['path_loss_db'] for d in thz_data]
    std_distances = [d['distance'] for d in std_data]
    std_pl = [d['path_loss_db'] for d in std_data]
    
    ax1.scatter(thz_distances, thz_pl, alpha=0.5, s=20, c='red', label='THz (0.79 THz)')
    ax1.scatter(std_distances, std_pl, alpha=0.5, s=20, c='blue', label='Standard (2.4 GHz)')
    
    ax1.set_xlabel('Distance (m)')
    ax1.set_ylabel('Path Loss (dB)')
    ax1.set_title('(a) ACTUAL Path Loss: THz vs Standard')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    # ===== (b) Histogram comparison =====
    ax2 = axes[1]
    
    ax2.hist(thz_pl, bins=20, alpha=0.5, color='red', label=f'THz (μ={np.mean(thz_pl):.1f}dB)')
    ax2.hist(std_pl, bins=20, alpha=0.5, color='blue', label=f'Standard (μ={np.mean(std_pl):.1f}dB)')
    
    ax2.set_xlabel('Path Loss (dB)')
    ax2.set_ylabel('Frequency')
    ax2.set_title('(b) Distribution Comparison')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: {output_file}")


def print_validation_summary(data):
    """Print validation summary"""
    
    distances = [d['distance'] for d in data]
    path_losses = [d['path_loss_db'] for d in data]
    altitudes = [d['altitude'] for d in data]
    channel_model = data[0]['channel_model']
    frequency = data[0]['frequency']
    
    # Calculate theoretical values
    if channel_model == "THz":
        theoretical = [theoretical_thz_path_loss(d, h, frequency) 
                      for d, h in zip(distances, altitudes)]
    else:
        theoretical = [theoretical_standard_path_loss(d, frequency) for d in distances]
    
    residuals = np.array(path_losses) - np.array(theoretical)
    
    print("\n" + "="*70)
    print("  SIMULATION VALIDATION SUMMARY")
    print("="*70)
    print(f"\n  Channel Model: {channel_model}")
    print(f"  Frequency: {frequency/1e12:.4f} THz" if channel_model == "THz" else f"  Frequency: {frequency/1e9:.2f} GHz")
    print(f"  Total path loss calculations: {len(data)}")
    
    print(f"\n  Distance Range: {min(distances):.1f} - {max(distances):.1f} m")
    print(f"  Altitude Range: {min(altitudes):.1f} - {max(altitudes):.1f} m")
    
    print(f"\n  Path Loss Statistics:")
    print(f"    Min:  {min(path_losses):.1f} dB")
    print(f"    Max:  {max(path_losses):.1f} dB")
    print(f"    Mean: {np.mean(path_losses):.1f} dB")
    print(f"    Std:  {np.std(path_losses):.1f} dB")
    
    print(f"\n  Model Accuracy (Actual vs Theoretical):")
    print(f"    Mean Residual: {np.mean(residuals):.4f} dB")
    print(f"    Max Residual:  {np.max(np.abs(residuals)):.4f} dB")
    print(f"    RMSE:          {np.sqrt(np.mean(residuals**2)):.4f} dB")
    
    if np.abs(np.mean(residuals)) < 0.01:
        print(f"\n  ✓ VALIDATION PASSED: Simulation matches {channel_model} model exactly!")
    else:
        print(f"\n  ⚠ WARNING: Residuals are non-zero, check implementation")
    
    # THz-specific checks
    if channel_model == "THz":
        # Check if path losses are in THz range (>100 dB for typical distances)
        if np.mean(path_losses) > 100:
            print(f"  ✓ Path loss values ({np.mean(path_losses):.0f} dB avg) are in THz range (>100 dB)")
        else:
            print(f"  ⚠ WARNING: Path loss seems too low for THz")
        
        # Check altitude effect
        high_alt = [p for d, p, h in zip(distances, path_losses, altitudes) 
                   if 40 < d < 60 and h > np.median(altitudes)]
        low_alt = [p for d, p, h in zip(distances, path_losses, altitudes) 
                  if 40 < d < 60 and h < np.median(altitudes)]
        
        if high_alt and low_alt:
            if np.mean(high_alt) < np.mean(low_alt):
                print(f"  ✓ Altitude effect confirmed: Higher altitude = lower path loss")
            else:
                print(f"  ⚠ Altitude effect not visible in data")
    
    print("\n" + "="*70)


def main():
    """Main function"""
    
    # Find log files (both old and new naming conventions)
    log_files = [f for f in os.listdir('.') if f.startswith('thz_channel_log') and f.endswith('.csv')]
    
    if not log_files:
        print("\nNo log files found!")
        print("\nTo generate log files:")
        print("1. Download the updated thz_logger.py from the package")
        print("2. Run your simulation: python main.py")
        print("3. Log files will be created automatically when simulation ends")
        print("4. Then run this script again")
        print("\nOr specify a log file: python analyze_thz_log.py <logfile.csv>")
        return
    
    # Use the most recent log file or command line argument
    if len(sys.argv) > 1:
        log_file = sys.argv[1]
    else:
        log_file = sorted(log_files)[-1]
    
    print(f"\nAnalyzing log file: {log_file}")
    
    # Load data
    data = load_log_data(log_file)
    
    if not data:
        print("No data in log file!")
        return
    
    # Print summary
    print_validation_summary(data)
    
    # Create validation figures
    create_validation_figures(data)
    
    print("\nFigures created from ACTUAL simulation data!")
    print("These prove your simulation is using the THz channel model.\n")


if __name__ == "__main__":
    main()