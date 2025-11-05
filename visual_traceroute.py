#!/usr/bin/env python3
"""
Visual Traceroute Tool
A Python tool that performs traceroute and displays results with ASCII art
showing network zones and packet paths with timing information.
"""

import subprocess
import sys
import re
import socket
import argparse
from urllib.parse import urlparse
import time
from typing import List, Dict, Optional, Tuple

class VisualTraceroute:
    def __init__(self):
        self.hops = []
        self.max_hops = 30
        self.timeout = 5
        
    def resolve_hostname(self, target: str) -> str:
        """Resolve hostname to IP address"""
        try:
            # Parse URL if provided
            if target.startswith(('http://', 'https://')):
                parsed = urlparse(target)
                target = parsed.hostname
            
            ip = socket.gethostbyname(target)
            return ip
        except socket.gaierror:
            print(f"❌ Could not resolve hostname: {target}")
            sys.exit(1)
    
    def run_traceroute(self, target: str) -> List[Dict]:
        """Execute traceroute and parse results"""
        print(f"🔍 Tracing route to {target}...")
        print("=" * 60)
        
        try:
            # Use system traceroute command
            cmd = ['traceroute', '-n', '-w', str(self.timeout), target]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            
            if result.returncode != 0:
                print(f"❌ Traceroute failed: {result.stderr}")
                return []
            
            return self.parse_traceroute_output(result.stdout)
            
        except subprocess.TimeoutExpired:
            print("❌ Traceroute timed out")
            return []
        except FileNotFoundError:
            print("❌ traceroute command not found. Please install traceroute.")
            return []
    
    def parse_traceroute_output(self, output: str) -> List[Dict]:
        """Parse traceroute output into structured data"""
        hops = []
        lines = output.strip().split('\n')
        
        for line in lines:
            if not line.strip() or 'traceroute' in line.lower():
                continue
                
            # Parse hop line: "1  192.168.1.1  1.234 ms  1.456 ms  1.789 ms"
            hop_match = re.match(r'\s*(\d+)\s+([^\s]+)\s+(.*)', line)
            if hop_match:
                hop_num = int(hop_match.group(1))
                ip = hop_match.group(2)
                timings_str = hop_match.group(3)
                
                # Extract timing values
                timings = []
                time_matches = re.findall(r'(\d+\.?\d*)\s*ms', timings_str)
                for time_str in time_matches:
                    try:
                        timings.append(float(time_str))
                    except ValueError:
                        continue
                
                # Handle timeouts (*)
                timeout_count = timings_str.count('*')
                
                hop_info = {
                    'hop': hop_num,
                    'ip': ip if ip != '*' else 'timeout',
                    'timings': timings,
                    'avg_time': sum(timings) / len(timings) if timings else None,
                    'timeout_count': timeout_count,
                    'zone': self.classify_network_zone(ip)
                }
                
                hops.append(hop_info)
        
        return hops    

    def classify_network_zone(self, ip: str) -> str:
        """Classify IP address into network zones"""
        if ip == 'timeout' or ip == '*':
            return 'unknown'
        
        try:
            # Convert IP to integer for range checking
            parts = ip.split('.')
            if len(parts) != 4:
                return 'unknown'
            
            first_octet = int(parts[0])
            second_octet = int(parts[1])
            
            # Private networks
            if first_octet == 10:
                return 'private'
            elif first_octet == 172 and 16 <= second_octet <= 31:
                return 'private'
            elif first_octet == 192 and second_octet == 168:
                return 'private'
            elif first_octet == 127:
                return 'localhost'
            # ISP/Local networks (common patterns)
            elif first_octet in [100, 169]:
                return 'isp_local'
            # Public internet
            else:
                return 'internet'
                
        except (ValueError, IndexError):
            return 'unknown'
    
    def get_zone_symbol(self, zone: str) -> str:
        """Get ASCII symbol for network zone"""
        symbols = {
            'localhost': '🏠',
            'private': '🏢',
            'isp_local': '🌐',
            'internet': '☁️',
            'unknown': '❓'
        }
        return symbols.get(zone, '❓')
    
    def get_zone_color(self, zone: str) -> str:
        """Get color code for network zone (for terminals that support it)"""
        colors = {
            'localhost': '\033[92m',    # Green
            'private': '\033[94m',      # Blue
            'isp_local': '\033[93m',    # Yellow
            'internet': '\033[95m',     # Magenta
            'unknown': '\033[91m'       # Red
        }
        return colors.get(zone, '\033[0m')
    
    def draw_ascii_header(self):
        """Draw ASCII art header"""
        header = """
╔══════════════════════════════════════════════════════════════╗
║                    VISUAL TRACEROUTE                         ║
║                  Network Path Visualizer                     ║
╚══════════════════════════════════════════════════════════════╝
        """
        print(header)
    
    def draw_network_legend(self):
        """Draw legend for network zones"""
        print("\n📍 Network Zone Legend:")
        print("=" * 40)
        zones = [
            ('localhost', '🏠', 'Local Machine'),
            ('private', '🏢', 'Private Network'),
            ('isp_local', '🌐', 'ISP/Local Network'),
            ('internet', '☁️', 'Public Internet'),
            ('unknown', '❓', 'Unknown/Timeout')
        ]
        
        for zone, symbol, description in zones:
            color = self.get_zone_color(zone)
            print(f"  {color}{symbol} {description}\033[0m")
        print()
    
    def draw_hop_visualization(self, hop_info: Dict, is_last: bool = False):
        """Draw ASCII visualization for a single hop"""
        hop_num = hop_info['hop']
        ip = hop_info['ip']
        zone = hop_info['zone']
        timings = hop_info['timings']
        avg_time = hop_info['avg_time']
        timeout_count = hop_info['timeout_count']
        
        # Get zone symbol and color
        symbol = self.get_zone_symbol(zone)
        color = self.get_zone_color(zone)
        
        # Create timing display
        if avg_time is not None:
            time_display = f"{avg_time:.1f}ms"
            if len(timings) > 1:
                time_range = f"({min(timings):.1f}-{max(timings):.1f}ms)"
            else:
                time_range = ""
        else:
            time_display = "timeout"
            time_range = f"({timeout_count} timeouts)" if timeout_count > 0 else ""
        
        # Create the hop line
        if ip == 'timeout':
            hop_line = f"│ {hop_num:2d} │ {symbol} │ {'*':15s} │ {'timeout':>10s} │ {'':15s} │"
        else:
            hop_line = f"│ {hop_num:2d} │ {symbol} │ {ip:15s} │ {time_display:>10s} │ {time_range:15s} │"
        
        # Print with color
        print(f"{color}{hop_line}\033[0m")
        
        # Draw connection line to next hop (except for last hop)
        if not is_last:
            if avg_time is not None and avg_time > 100:
                connector = "│    ║ ═══════════════════════════════════════════════════════════ ║ (slow)"
            elif timeout_count > 0:
                connector = "│    ║ ┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅ ║ (timeout)"
            else:
                connector = "│    ║ ─────────────────────────────────────────────────────────── ║"
            print(connector)    

    def draw_route_table(self, hops: List[Dict]):
        """Draw the complete route visualization table"""
        if not hops:
            print("❌ No route data to display")
            return
        
        print("\n🛣️  Network Route Visualization:")
        print("=" * 80)
        
        # Table header
        header = "┌────┬───┬─────────────────┬────────────┬─────────────────┐"
        print(header)
        print("│ ## │ Z │       IP        │    TIME    │     RANGE       │")
        print("├────┼───┼─────────────────┼────────────┼─────────────────┤")
        
        # Draw each hop
        for i, hop in enumerate(hops):
            is_last = (i == len(hops) - 1)
            self.draw_hop_visualization(hop, is_last)
        
        # Table footer
        footer = "└────┴───┴─────────────────┴────────────┴─────────────────┘"
        print(footer)
    
    def draw_summary_stats(self, hops: List[Dict], target: str):
        """Draw summary statistics"""
        if not hops:
            return
        
        print(f"\n📊 Route Summary to {target}:")
        print("=" * 50)
        
        total_hops = len(hops)
        successful_hops = len([h for h in hops if h['avg_time'] is not None])
        timeout_hops = total_hops - successful_hops
        
        if successful_hops > 0:
            avg_times = [h['avg_time'] for h in hops if h['avg_time'] is not None]
            total_time = sum(avg_times)
            min_time = min(avg_times)
            max_time = max(avg_times)
            
            print(f"  🎯 Total Hops: {total_hops}")
            print(f"  ✅ Successful: {successful_hops}")
            print(f"  ❌ Timeouts: {timeout_hops}")
            print(f"  ⏱️  Total Time: {total_time:.1f}ms")
            print(f"  🚀 Fastest Hop: {min_time:.1f}ms")
            print(f"  🐌 Slowest Hop: {max_time:.1f}ms")
        else:
            print(f"  🎯 Total Hops: {total_hops}")
            print(f"  ❌ All hops timed out")
        
        # Zone distribution
        zone_counts = {}
        for hop in hops:
            zone = hop['zone']
            zone_counts[zone] = zone_counts.get(zone, 0) + 1
        
        print(f"\n  🌍 Network Zones:")
        for zone, count in zone_counts.items():
            symbol = self.get_zone_symbol(zone)
            print(f"    {symbol} {zone.title()}: {count} hops")
    
    def draw_ascii_path(self, hops: List[Dict]):
        """Draw a simplified ASCII path diagram"""
        if not hops:
            return
        
        print(f"\n🗺️  Simplified Path Diagram:")
        print("=" * 60)
        
        path_line = "YOU"
        for hop in hops:
            symbol = self.get_zone_symbol(hop['zone'])
            if hop['avg_time'] is not None:
                if hop['avg_time'] > 100:
                    connector = "═══"
                else:
                    connector = "───"
            else:
                connector = "┅┅┅"
            path_line += f" {connector}> {symbol}"
        
        print(f"  {path_line}")
        print()
    
    def run(self, target: str):
        """Main execution method"""
        self.draw_ascii_header()
        
        # Resolve target
        ip_target = self.resolve_hostname(target)
        print(f"🎯 Target: {target} ({ip_target})")
        
        # Show legend
        self.draw_network_legend()
        
        # Run traceroute
        hops = self.run_traceroute(ip_target)
        
        if hops:
            # Draw visualizations
            self.draw_route_table(hops)
            self.draw_ascii_path(hops)
            self.draw_summary_stats(hops, target)
        else:
            print("❌ No traceroute data available")

def main():
    parser = argparse.ArgumentParser(
        description="Visual Traceroute - Network path visualizer with ASCII art",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python visual_traceroute.py google.com
  python visual_traceroute.py https://github.com
  python visual_traceroute.py 8.8.8.8
        """
    )
    
    parser.add_argument(
        'target',
        help='Target hostname, URL, or IP address to trace'
    )
    
    parser.add_argument(
        '--max-hops',
        type=int,
        default=30,
        help='Maximum number of hops (default: 30)'
    )
    
    parser.add_argument(
        '--timeout',
        type=int,
        default=5,
        help='Timeout in seconds for each hop (default: 5)'
    )
    
    args = parser.parse_args()
    
    # Create and run visual traceroute
    vtr = VisualTraceroute()
    vtr.max_hops = args.max_hops
    vtr.timeout = args.timeout
    
    try:
        vtr.run(args.target)
    except KeyboardInterrupt:
        print("\n\n❌ Traceroute interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()