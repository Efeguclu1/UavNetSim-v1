"""
THz Channel Data Logger
The logger auto-starts on first use and auto-saves when Python exits.
"""

import os
import csv
import time
import atexit
from datetime import datetime

class THzChannelLogger:
    """Logs path loss calculations during simulation for validation"""
    
    def __init__(self, enabled=True, log_file=None):
        self.enabled = enabled
        self.data = []
        self.start_time = None
        self.log_count = 0
        self.started = False
        self.saved = False
        
        if log_file is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            self.log_file = f"thz_channel_log_{timestamp}.csv"
        else:
            self.log_file = log_file
        
        # Register auto-save on exit
        atexit.register(self._auto_save)
    
    def _auto_start(self):
        """Auto-start on first use"""
        if not self.started:
            self.start_time = time.time()
            self.started = True
            print(f"\n[THzLogger] Started logging path loss calculations...")
    
    def _auto_save(self):
        """Auto-save on Python exit"""
        if self.started and not self.saved and self.data:
            print(f"\n[THzLogger] Auto-saving {len(self.data)} records...")
            self.save_log()
    
    def start(self):
        """Start logging session"""
        self.start_time = time.time()
        self.data = []
        self.log_count = 0
        self.started = True
        self.saved = False
        print(f"[THzLogger] Started logging to {self.log_file}")
    
    def log_path_loss(self, tx_id, rx_id, distance, altitude, frequency, 
                      path_loss_db, channel_model, sim_time=None):
        """
        Log a single path loss calculation.
        """
        if not self.enabled:
            return
        
        # Auto-start if not started
        self._auto_start()
        
        self.data.append({
            'sim_time': sim_time,
            'tx_id': tx_id,
            'rx_id': rx_id,
            'distance': round(distance, 4),
            'altitude': round(altitude, 4),
            'frequency': frequency,
            'path_loss_db': round(path_loss_db, 4),
            'channel_model': channel_model,
            'wall_time': round(time.time() - self.start_time, 4) if self.start_time else 0
        })
        self.log_count += 1
    
    def save_log(self):
        """Save logged data to CSV file"""
        if not self.data:
            print("[THzLogger] No data to save")
            return None
        
        if self.saved:
            return self.log_file
        
        # Save all data to single CSV
        try:
            with open(self.log_file, 'w', newline='') as f:
                fieldnames = ['sim_time', 'tx_id', 'rx_id', 'distance', 'altitude', 
                             'frequency', 'path_loss_db', 'channel_model', 'wall_time']
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(self.data)
            
            self.saved = True
            print(f"[THzLogger] ✓ Saved {len(self.data)} path loss records to: {self.log_file}")
            
            # Print summary
            self._print_summary()
            
            return self.log_file
            
        except Exception as e:
            print(f"[THzLogger] Error saving log: {e}")
            return None
    
    def _print_summary(self):
        """Print quick summary after saving"""
        if not self.data:
            return
        
        distances = [d['distance'] for d in self.data]
        path_losses = [d['path_loss_db'] for d in self.data]
        channel = self.data[0]['channel_model']
        freq = self.data[0]['frequency']
        
        print(f"\n[THzLogger] Summary:")
        print(f"  Channel: {channel} @ {freq/1e12:.2f} THz" if channel == "THz" else f"  Channel: {channel} @ {freq/1e9:.2f} GHz")
        print(f"  Records: {len(self.data)}")
        print(f"  Distance range: {min(distances):.1f} - {max(distances):.1f} m")
        print(f"  Path loss range: {min(path_losses):.1f} - {max(path_losses):.1f} dB")
        print(f"  Mean path loss: {sum(path_losses)/len(path_losses):.1f} dB")
        
        # Validation check
        if channel == "THz" and sum(path_losses)/len(path_losses) > 100:
            print(f"  ✓ Values confirm THz model is active (>100 dB)")
        elif channel == "standard" and sum(path_losses)/len(path_losses) < 100:
            print(f"  ✓ Values confirm Standard model is active (<100 dB)")


# Global logger instance - auto-starts and auto-saves
thz_logger = THzChannelLogger(enabled=True)


def get_logger():
    """Get the global logger instance"""
    return thz_logger


def enable_logging(log_file=None):
    """Enable THz channel logging with optional custom filename"""
    global thz_logger
    thz_logger = THzChannelLogger(enabled=True, log_file=log_file)
    thz_logger.start()


def disable_logging():
    """Disable THz channel logging"""
    global thz_logger
    thz_logger.enabled = False


def save_and_get_logfile():
    """Manually save log and return filename"""
    return thz_logger.save_log()