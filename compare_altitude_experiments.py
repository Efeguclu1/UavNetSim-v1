#!/usr/bin/env python3
"""
Compare Altitude Experiment Results

Run this AFTER completing all 4 altitude scenarios.
This creates a publication-quality figure showing altitude effect.

Usage:
    python compare_altitude_experiments.py

Required files (rename your logs to these names):
    - scenario1_low_altitude.csv
    - scenario2_medium_altitude.csv
    - scenario3_high_altitude.csv
    - scenario4_very_high_altitude.csv

Or just put all your thz_channel_log_*.csv files in the directory
and the script will analyze them by altitude.
"""

import os
import sys
import csv
import numpy as np
import matplotlib.pyplot as plt
from collections import defaultdict

def load_log(log_file):
    """Load a log file"""
    data = []
    with open(log_file, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            data.append({
                'distance': float(row['distance']),
                'altitude': float(row['altitude']),
                'path_loss_db': float(row['path_loss_db']),
            })
    return data


def analyze_scenario(data, name):
    """Analyze a single scenario"""
    distances = np.array([d['distance'] for d in data])
    altitudes = np.array([d['altitude'] for d in data])
    path_losses = np.array([d['path_loss_db'] for d in data])
    
    return {
        'name': name,
        'samples': len(data),
        'mean_altitude': np.mean(altitudes),
        'min_altitude': np.min(altitudes),
        'max_altitude': np.max(altitudes),
        'mean_distance': np.mean(distances),
        'std_distance': np.std(distances),
        'mean_path_loss': np.mean(path_losses),
        'std_path_loss': np.std(path_losses),
        'min_path_loss': np.min(path_losses),
        'max_path_loss': np.max(path_losses),
        'distances': distances,
        'altitudes': altitudes,
        'path_losses': path_losses,
    }


def normalize_path_loss_by_distance(results):
    """
    Normalize path loss to a reference distance to isolate altitude effect.
    Uses linear regression to estimate PL at reference distance for each scenario.
    """
    ref_distance = 50  # Reference distance in meters
    
    normalized = []
    for r in results:
        # Fit log-distance path loss model: PL = a * log10(d) + b
        log_d = np.log10(r['distances'])
        coeffs = np.polyfit(log_d, r['path_losses'], 1)
        
        # Estimate PL at reference distance
        pl_at_ref = coeffs[0] * np.log10(ref_distance) + coeffs[1]
        
        normalized.append({
            **r,
            'normalized_pl': pl_at_ref,
            'pl_slope': coeffs[0],
            'pl_intercept': coeffs[1]
        })
    
    return normalized


def create_comparison_figure(results, output_file='altitude_comparison_empirical.png'):
    """Create publication-quality comparison figure"""
    
    fig = plt.figure(figsize=(16, 12))
    
    # Sort results by altitude
    results = sorted(results, key=lambda x: x['mean_altitude'])
    
    colors = plt.cm.viridis(np.linspace(0.2, 0.9, len(results)))
    
    # ===== (a) Path Loss vs Distance for each altitude =====
    ax1 = fig.add_subplot(2, 2, 1)
    
    for r, color in zip(results, colors):
        ax1.scatter(r['distances'], r['path_losses'], c=[color], alpha=0.5, s=20,
                   label=f"h={r['mean_altitude']:.0f}m (n={r['samples']})")
        
        # Add trend line
        log_d = np.log10(r['distances'])
        coeffs = np.polyfit(log_d, r['path_losses'], 1)
        d_range = np.linspace(r['distances'].min(), r['distances'].max(), 100)
        pl_fit = coeffs[0] * np.log10(d_range) + coeffs[1]
        ax1.plot(d_range, pl_fit, color=color, linewidth=2, linestyle='--')
    
    ax1.set_xlabel('Distance (m)', fontsize=12)
    ax1.set_ylabel('Path Loss (dB)', fontsize=12)
    ax1.set_title('(a) EMPIRICAL: Path Loss vs Distance at Different Altitudes', fontsize=13)
    ax1.legend(loc='lower right', fontsize=9)
    ax1.grid(True, alpha=0.3)
    
    # ===== (b) Mean Path Loss vs Altitude =====
    ax2 = fig.add_subplot(2, 2, 2)
    
    mean_alts = [r['mean_altitude'] for r in results]
    mean_pls = [r['mean_path_loss'] for r in results]
    std_pls = [r['std_path_loss'] for r in results]
    
    ax2.errorbar(mean_alts, mean_pls, yerr=std_pls, fmt='o-', markersize=12,
                capsize=8, capthick=2, linewidth=2, color='steelblue')
    
    # Add trend line
    if len(results) >= 2:
        z = np.polyfit(mean_alts, mean_pls, 1)
        alt_range = np.linspace(min(mean_alts), max(mean_alts), 100)
        ax2.plot(alt_range, np.polyval(z, alt_range), 'r--', linewidth=2,
                label=f'Trend: {z[0]:.4f} dB/m')
        ax2.legend(fontsize=11)
    
    ax2.set_xlabel('Mean Altitude (m)', fontsize=12)
    ax2.set_ylabel('Mean Path Loss (dB)', fontsize=12)
    ax2.set_title('(b) EMPIRICAL: Altitude Effect on Path Loss', fontsize=13)
    ax2.grid(True, alpha=0.3)
    
    # Add annotation
    if len(results) >= 2 and z[0] < 0:
        ax2.annotate('✓ Higher altitude = Lower path loss', 
                    xy=(0.5, 0.95), xycoords='axes fraction',
                    ha='center', va='top', fontsize=11,
                    bbox=dict(boxstyle='round', facecolor='lightgreen', alpha=0.8))
    
    # ===== (c) Normalized Path Loss (at reference distance) =====
    ax3 = fig.add_subplot(2, 2, 3)
    
    # Normalize to isolate altitude effect
    norm_results = normalize_path_loss_by_distance(results)
    norm_pls = [r['normalized_pl'] for r in norm_results]
    
    bars = ax3.bar(range(len(results)), norm_pls, color=colors, alpha=0.8, edgecolor='black')
    ax3.set_xticks(range(len(results)))
    ax3.set_xticklabels([f"h≈{r['mean_altitude']:.0f}m" for r in results], fontsize=10)
    ax3.set_xlabel('Altitude Scenario', fontsize=12)
    ax3.set_ylabel('Path Loss at d=50m (dB)', fontsize=12)
    ax3.set_title('(c) EMPIRICAL: Normalized Path Loss (at reference distance)', fontsize=13)
    ax3.grid(True, alpha=0.3, axis='y')
    
    # Add values on bars
    for bar, pl in zip(bars, norm_pls):
        ax3.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.3,
                f'{pl:.1f}', ha='center', va='bottom', fontsize=11, fontweight='bold')
    
    # Add improvement annotation
    if len(norm_pls) >= 2:
        improvement = norm_pls[0] - norm_pls[-1]
        ax3.annotate(f'Δ = {improvement:.1f} dB\nimprovement',
                    xy=(len(results)-0.5, (norm_pls[0] + norm_pls[-1])/2),
                    fontsize=10, ha='center',
                    bbox=dict(boxstyle='round', facecolor='yellow', alpha=0.7))
    
    # ===== (d) Summary Table =====
    ax4 = fig.add_subplot(2, 2, 4)
    ax4.axis('off')
    
    # Create table
    table_data = [['Scenario', 'Alt Range (m)', 'Mean Dist (m)', 'Mean PL (dB)', 'σ (dB)']]
    for r in results:
        table_data.append([
            f"h≈{r['mean_altitude']:.0f}m",
            f"{r['min_altitude']:.0f}-{r['max_altitude']:.0f}",
            f"{r['mean_distance']:.1f}",
            f"{r['mean_path_loss']:.1f}",
            f"{r['std_path_loss']:.1f}"
        ])
    
    # Add comparison row
    if len(results) >= 2:
        alt_change = results[-1]['mean_altitude'] - results[0]['mean_altitude']
        pl_change = results[0]['mean_path_loss'] - results[-1]['mean_path_loss']
        table_data.append(['', '', '', '', ''])
        table_data.append([
            'EFFECT',
            f'+{alt_change:.0f}m',
            '-',
            f'{pl_change:+.1f} dB',
            '-'
        ])
    
    table = ax4.table(cellText=table_data, loc='center', cellLoc='center',
                      colWidths=[0.2, 0.2, 0.2, 0.2, 0.15])
    table.auto_set_font_size(False)
    table.set_fontsize(11)
    table.scale(1.2, 2.0)
    
    # Style
    for j in range(5):
        table[(0, j)].set_facecolor('#2c3e50')
        table[(0, j)].set_text_props(color='white', fontweight='bold')
    
    # Highlight last row
    if len(results) >= 2:
        for j in range(5):
            table[(len(table_data)-1, j)].set_facecolor('#d5f5e3')
            table[(len(table_data)-1, j)].set_text_props(fontweight='bold')
    
    ax4.set_title('(d) EMPIRICAL Results Summary', fontsize=13, pad=20)
    
    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"\nSaved: {output_file}")


def print_summary(results):
    """Print text summary"""
    print("\n" + "="*70)
    print("  EMPIRICAL ALTITUDE COMPARISON - SUMMARY")
    print("="*70)
    
    results = sorted(results, key=lambda x: x['mean_altitude'])
    
    print(f"\n{'Scenario':<20} {'Altitude (m)':<15} {'Mean PL (dB)':<15} {'Samples':<10}")
    print("-"*60)
    
    for r in results:
        print(f"{r['name']:<20} {r['mean_altitude']:<15.1f} {r['mean_path_loss']:<15.1f} {r['samples']:<10}")
    
    if len(results) >= 2:
        alt_change = results[-1]['mean_altitude'] - results[0]['mean_altitude']
        pl_change = results[0]['mean_path_loss'] - results[-1]['mean_path_loss']
        
        print("-"*60)
        print(f"\nALTITUDE EFFECT:")
        print(f"  Altitude increase: {alt_change:.0f} m")
        print(f"  Path loss reduction: {pl_change:.1f} dB")
        print(f"  Rate: {pl_change/alt_change*1000:.2f} dB per 1000m altitude")
        
        if pl_change > 0:
            print(f"\n  ✅ CONFIRMED: Higher altitude reduces THz path loss!")
            print(f"     (Due to less water vapor → less molecular absorption)")
        else:
            print(f"\n  ⚠ Unexpected: Check if distances are comparable between scenarios")
    
    print("="*70)


def main():
    print("\n" + "="*70)
    print("  ALTITUDE EXPERIMENT COMPARISON")
    print("="*70)
    
    # Look for scenario files first
    scenario_files = {
        'Low Altitude': 'scenario1_low_altitude.csv',
        'Medium Altitude': 'scenario2_medium_altitude.csv',
        'High Altitude': 'scenario3_high_altitude.csv',
        'Very High Altitude': 'scenario4_very_high_altitude.csv',
    }
    
    results = []
    
    # Check for named scenario files
    found_scenarios = False
    for name, filename in scenario_files.items():
        if os.path.exists(filename):
            found_scenarios = True
            print(f"  Found: {filename}")
            data = load_log(filename)
            if data:
                results.append(analyze_scenario(data, name))
    
    # If no named scenarios, look for any THz log files
    if not found_scenarios:
        print("\n  No named scenario files found.")
        print("  Looking for thz_channel_log_*.csv files...")
        
        log_files = sorted([f for f in os.listdir('.') if f.startswith('thz_channel_log') and f.endswith('.csv')])
        
        if not log_files:
            print("\n  ERROR: No log files found!")
            print("\n  Please either:")
            print("  1. Run the 4 altitude scenarios and rename files as:")
            print("     - scenario1_low_altitude.csv")
            print("     - scenario2_medium_altitude.csv")
            print("     - scenario3_high_altitude.csv")
            print("     - scenario4_very_high_altitude.csv")
            print("\n  2. Or place your thz_channel_log_*.csv files here")
            return
        
        for i, log_file in enumerate(log_files):
            print(f"  Found: {log_file}")
            data = load_log(log_file)
            if data:
                results.append(analyze_scenario(data, f"Scenario {i+1}"))
    
    if len(results) < 2:
        print("\n  ERROR: Need at least 2 scenarios to compare!")
        print("  Please run more simulations at different altitudes.")
        return
    
    # Print summary
    print_summary(results)
    
    # Create figure
    create_comparison_figure(results)
    
    print("\n  Done! Check 'altitude_comparison_empirical.png'")


if __name__ == "__main__":
    main()