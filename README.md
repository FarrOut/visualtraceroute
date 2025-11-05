# Visual Traceroute Tool

A Python-based visual traceroute tool that displays network paths with beautiful ASCII art, showing different network zones and timing information.

## Features

- 🎨 **ASCII Art Visualization** - Beautiful visual representation of network paths
- 🌍 **Network Zone Classification** - Automatically categorizes hops into zones (localhost, private, ISP, internet)
- ⏱️ **Timing Analysis** - Shows response times with visual indicators for slow connections
- 📊 **Summary Statistics** - Comprehensive route analysis and statistics
- 🗺️ **Path Diagrams** - Simplified visual path representation
- 🎯 **URL Support** - Accepts URLs, hostnames, or IP addresses

## Requirements

- Python 3.6+
- `traceroute` command (usually pre-installed on Linux/macOS)

## Installation

```bash
# Make the script executable
chmod +x visual_traceroute.py
```

## Usage

```bash
# Trace to a hostname
python visual_traceroute.py google.com

# Trace to a URL
python visual_traceroute.py https://github.com

# Trace to an IP address
python visual_traceroute.py 8.8.8.8

# With custom options
python visual_traceroute.py google.com --max-hops 20 --timeout 3
```

## Options

- `--max-hops`: Maximum number of hops (default: 30)
- `--timeout`: Timeout in seconds for each hop (default: 5)

## Network Zones

The tool automatically classifies network hops into different zones:

- 🏠 **Localhost** - Local machine (127.x.x.x)
- 🏢 **Private** - Private networks (10.x.x.x, 192.168.x.x, 172.16-31.x.x)
- 🌐 **ISP/Local** - ISP and local networks
- ☁️ **Internet** - Public internet addresses
- ❓ **Unknown** - Timeouts or unclassified addresses

## Example Output

```
╔══════════════════════════════════════════════════════════════╗
║                    VISUAL TRACEROUTE                         ║
║                  Network Path Visualizer                     ║
╚══════════════════════════════════════════════════════════════╝

🎯 Target: google.com (142.250.191.14)

📍 Network Zone Legend:
========================================
  🏠 Local Machine
  🏢 Private Network
  🌐 ISP/Local Network
  ☁️ Public Internet
  ❓ Unknown/Timeout

🛣️  Network Route Visualization:
================================================================================
┌────┬───┬─────────────────┬────────────┬─────────────────┐
│ ## │ Z │       IP        │    TIME    │     RANGE       │
├────┼───┼─────────────────┼────────────┼─────────────────┤
│  1 │ 🏢 │ 192.168.1.1     │      2.1ms │ (1.9-2.3ms)    │
│    ║ ─────────────────────────────────────────────────────────── ║
│  2 │ 🌐 │ 10.0.0.1        │     15.4ms │ (14.2-16.8ms)   │
│    ║ ─────────────────────────────────────────────────────────── ║
│  3 │ ☁️ │ 142.250.191.14  │     25.7ms │ (24.1-27.3ms)   │
└────┴───┴─────────────────┴────────────┴─────────────────┘

🗺️  Simplified Path Diagram:
============================================================
  YOU ───> 🏢 ───> 🌐 ───> ☁️

📊 Route Summary to google.com:
==================================================
  🎯 Total Hops: 3
  ✅ Successful: 3
  ❌ Timeouts: 0
  ⏱️  Total Time: 43.2ms
  🚀 Fastest Hop: 2.1ms
  🐌 Slowest Hop: 25.7ms

  🌍 Network Zones:
    🏢 Private: 1 hops
    🌐 Isp_Local: 1 hops
    ☁️ Internet: 1 hops
```

## Notes

- Requires `traceroute` to be installed on your system
- Some networks may block ICMP packets, resulting in timeouts
- The tool uses color coding in terminals that support ANSI colors
- Network zone classification is based on common IP address ranges