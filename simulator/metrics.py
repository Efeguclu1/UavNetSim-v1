import numpy as np
import csv
from collections import defaultdict
from datetime import datetime
from utils import config


class Metrics:
    """
    Tools for statistics of network performance

    1. Packet Delivery Ratio (PDR): is the ratio of number of packets received at the destinations to the number
       of packets sent from the sources
    2. Average end-to-end (E2E) delay: is the time a packet takes to route from a source to its destination through
       the network. It is the time the data packet reaches the destination minus the time the data packet was generated
       in the source node
    3. Routing Load: is calculated as the ratio between the numbers of control Packets transmitted
       to the number of packets actually received. NRL can reflect the average number of control packets required to
       successfully transmit a data packet and reflect the efficiency of the routing protocol
    4. Throughput: it can be defined as a measure of how fast the data is sent from its source to its intended
       destination without loss. In our simulation, each time the destination receives a data packet, the throughput is
       calculated and finally averaged
    5. Hop count: used to record the number of router output ports through which the packet should pass.

    References:
        [1] Rani. N, Sharma. P, Sharma. P., "Performance Comparison of Various Routing Protocols in Different Mobility
            Models," in arXiv preprint arXiv:1209.5507, 2012.
        [2] Gulati M K, Kumar K. "Performance Comparison of Mobile Ad Hoc Network Routing Protocols," International
            Journal of Computer Networks & Communications. vol. 6, no. 2, pp. 127, 2014.

    Author: Zihao Zhou, eezihaozhou@gmail.com
    Created at: 2024/1/11
    Updated at: 2025/4/22
    """

    def __init__(self, simulator):
        self.simulator = simulator

        self.control_packet_num = 0

        self.datapacket_generated = set()  # all data packets generated
        self.datapacket_arrived = set()  # all data packets that arrives the destination
        self.datapacket_generated_num = 0

        self.delivery_time = []
        self.deliver_time_dict = defaultdict()

        self.throughput = []
        self.throughput_dict = defaultdict()

        self.hop_cnt = []
        self.hop_cnt_dict = defaultdict()

        self.mac_delay = []

        self.collision_num = 0
        
        # ======================= TIME-SERIES METRICS ======================= #
        # Sampling interval: 0.5 seconds = 500,000 microseconds
        self.sampling_interval = 0.5 * 1e6  # in us
        
        # Time-series data storage (PER-INTERVAL metrics)
        self.time_points = []                    # time in seconds
        self.packets_per_interval = []           # packets received in this interval
        self.throughput_per_interval = []        # throughput in Kbps (this interval only)
        self.collisions_per_interval = []        # collisions in this interval
        self.e2e_delay_per_interval = []         # avg E2E delay of packets in this interval (ms)
        self.latency_per_interval = []           # avg MAC latency in this interval (ms)
        
        # PDR tracking
        self.pdr_over_time = []                  # cumulative PDR (%) at each sample
        self.packets_generated_over_time = []   # total packets generated so far
        self.packets_delivered_over_time = []   # total packets delivered so far
        
        # Cumulative metrics (for reference)
        self.cumulative_packets = []             # total packets received so far
        self.cumulative_collisions = []          # total collisions so far
        
        # Tracking for interval calculations
        self._last_packets_received = 0
        self._last_collision_count = 0
        self._last_mac_delay_count = 0
        self._last_throughput_keys = set()
        self._last_e2e_keys = set()
        self._last_packets_generated = 0

    def calculate_metrics(self, received_packet):
        """Calculate the corresponding metrics when the destination receives a data packet successfully"""
        latency = self.simulator.env.now - received_packet.creation_time  # in us

        self.deliver_time_dict[received_packet.packet_id] = latency
        self.throughput_dict[received_packet.packet_id] = received_packet.packet_length / (latency / 1e6)
        self.hop_cnt_dict[received_packet.packet_id] = received_packet.get_current_ttl()
        self.datapacket_arrived.add(received_packet.packet_id)

    def sample_metrics_process(self):
        """
        SimPy process that samples metrics every 0.5 seconds.
        This should be started as: env.process(metrics.sample_metrics_process())
        """
        while True:
            yield self.simulator.env.timeout(self.sampling_interval)
            self._sample_current_metrics()
    
    def _sample_current_metrics(self):
        """Take a snapshot of current metrics for time-series analysis (PER-INTERVAL)"""
        current_time_s = self.simulator.env.now / 1e6  # convert us to seconds
        
        # ===== PACKETS THIS INTERVAL =====
        current_packets = len(self.datapacket_arrived)
        packets_this_interval = current_packets - self._last_packets_received
        
        # ===== THROUGHPUT THIS INTERVAL =====
        # Get only the new packets since last sample
        current_keys = set(self.throughput_dict.keys())
        new_keys = current_keys - self._last_throughput_keys
        
        if new_keys:
            new_throughputs = [self.throughput_dict[k] for k in new_keys]
            throughput_this_interval = np.mean(new_throughputs) / 1e3  # Kbps
        else:
            throughput_this_interval = 0.0
        
        # ===== COLLISIONS THIS INTERVAL =====
        collisions_this_interval = self.collision_num - self._last_collision_count
        
        # ===== E2E DELAY THIS INTERVAL =====
        # Get E2E delays only for packets received this interval
        current_e2e_keys = set(self.deliver_time_dict.keys())
        new_e2e_keys = current_e2e_keys - self._last_e2e_keys
        
        if new_e2e_keys:
            new_e2e_delays = [self.deliver_time_dict[k] for k in new_e2e_keys]
            e2e_delay_this_interval = np.mean(new_e2e_delays) / 1e3  # ms
        else:
            e2e_delay_this_interval = 0.0
        
        # ===== MAC LATENCY THIS INTERVAL =====
        new_mac_delays = self.mac_delay[self._last_mac_delay_count:]
        if new_mac_delays:
            latency_this_interval = np.mean(new_mac_delays)  # already in ms
        else:
            latency_this_interval = 0.0
        
        # ===== PDR (CUMULATIVE) =====
        packets_generated = self.datapacket_generated_num
        packets_delivered = len(self.datapacket_arrived)
        
        if packets_generated > 0:
            pdr = (packets_delivered / packets_generated) * 100  # percentage
        else:
            pdr = 0.0
        
        # ===== STORE THE SAMPLES =====
        self.time_points.append(current_time_s)
        self.packets_per_interval.append(packets_this_interval)
        self.throughput_per_interval.append(throughput_this_interval)
        self.collisions_per_interval.append(collisions_this_interval)
        self.e2e_delay_per_interval.append(e2e_delay_this_interval)
        self.latency_per_interval.append(latency_this_interval)
        
        # PDR metrics
        self.pdr_over_time.append(pdr)
        self.packets_generated_over_time.append(packets_generated)
        self.packets_delivered_over_time.append(packets_delivered)
        
        # Cumulative metrics
        self.cumulative_packets.append(current_packets)
        self.cumulative_collisions.append(self.collision_num)
        
        # ===== UPDATE TRACKING FOR NEXT INTERVAL =====
        self._last_packets_received = current_packets
        self._last_collision_count = self.collision_num
        self._last_mac_delay_count = len(self.mac_delay)
        self._last_throughput_keys = current_keys.copy()
        self._last_e2e_keys = current_e2e_keys.copy()
        self._last_packets_generated = packets_generated

    def save_to_csv(self, filename=None):
        """
        Save time-series metrics to CSV file.
        Filename format: metrics_{ROUTING}_{CHANNEL}_{timestamp}.csv
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            routing = getattr(config, 'ROUTING_PROTOCOL', 'unknown')
            channel = config.CHANNEL_MODEL
            filename = f"metrics_{routing}_{channel}_{timestamp}.csv"
        
        if len(self.time_points) == 0:
            print("[Metrics] No time-series data to save.")
            return None
        
        try:
            with open(filename, 'w', newline='') as f:
                writer = csv.writer(f)
                # Write header - now with PDR
                writer.writerow([
                    'time_s', 
                    'pdr_percent',            # cumulative PDR (%)
                    'packets_delivered',      # cumulative packets delivered
                    'packets_generated',      # cumulative packets generated
                    'packets_interval',       # packets received this interval
                    'throughput_kbps',        # throughput this interval
                    'collisions_interval',    # collisions this interval
                    'e2e_delay_ms',           # avg E2E delay this interval
                    'latency_ms',             # avg MAC latency this interval
                    'total_collisions'        # cumulative collisions
                ])
                # Write data
                for i in range(len(self.time_points)):
                    writer.writerow([
                        round(self.time_points[i], 2),
                        round(self.pdr_over_time[i], 2),
                        self.packets_delivered_over_time[i],
                        self.packets_generated_over_time[i],
                        self.packets_per_interval[i],
                        round(self.throughput_per_interval[i], 2),
                        self.collisions_per_interval[i],
                        round(self.e2e_delay_per_interval[i], 4),
                        round(self.latency_per_interval[i], 4),
                        self.cumulative_collisions[i]
                    ])
            
            print(f"[Metrics] Time-series data saved to: {filename}")
            print(f"[Metrics] Total samples: {len(self.time_points)}")
            return filename
            
        except Exception as e:
            print(f"[Metrics] Error saving CSV: {e}")
            return None

    def print_metrics(self):
        # calculate the average end-to-end delay
        e2e_delay = np.mean(list(self.deliver_time_dict.values())) / 1e3

        # calculate the packet delivery ratio
        pdr = len(self.datapacket_arrived) / self.datapacket_generated_num * 100  # in %

        # calculate the throughput
        throughput = np.mean(list(self.throughput_dict.values())) / 1e3

        # calculate the hop count
        hop_cnt = np.mean(list(self.hop_cnt_dict.values()))

        # calculate the routing load
        rl = self.control_packet_num / len(self.datapacket_arrived)

        # channel access delay
        average_mac_delay = np.mean(self.mac_delay)

        print('Totally send: ', self.datapacket_generated_num, ' data packets')
        print('Packet delivery ratio is: ', pdr, '%')
        print('Average end-to-end delay is: ', e2e_delay, 'ms')
        print('Routing load is: ', rl)
        print('Average throughput is: ', throughput, 'Kbps')
        print('Average hop count is: ', hop_cnt)
        print('Collision num is: ', self.collision_num)
        print('Average mac delay is: ', average_mac_delay, 'ms')
