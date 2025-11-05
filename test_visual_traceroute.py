#!/usr/bin/env python3
"""
Comprehensive unit tests for Visual Traceroute Tool
Tests all functionality including network operations, parsing, and visualization.
"""

import unittest
from unittest.mock import patch, MagicMock, call
import sys
import io
import socket
import subprocess
from visual_traceroute import VisualTraceroute


class TestVisualTraceroute(unittest.TestCase):
    """Test cases for VisualTraceroute class"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.vtr = VisualTraceroute()
        self.sample_traceroute_output = """traceroute to google.com (142.250.191.14), 30 hops max, 60 byte packets
 1  192.168.1.1  2.123 ms  2.456 ms  2.789 ms
 2  10.0.0.1  15.234 ms  15.567 ms  15.890 ms
 3  * * *
 4  172.16.1.1  25.123 ms  * 26.456 ms
 5  142.250.191.14  35.789 ms  36.012 ms  36.345 ms"""

    def test_init(self):
        """Test VisualTraceroute initialization"""
        vtr = VisualTraceroute()
        self.assertEqual(vtr.hops, [])
        self.assertEqual(vtr.max_hops, 30)
        self.assertEqual(vtr.timeout, 5)

    @patch('socket.gethostbyname')
    def test_resolve_hostname_success(self, mock_gethostbyname):
        """Test successful hostname resolution"""
        mock_gethostbyname.return_value = '8.8.8.8'
        result = self.vtr.resolve_hostname('google.com')
        self.assertEqual(result, '8.8.8.8')
        mock_gethostbyname.assert_called_once_with('google.com')

    @patch('socket.gethostbyname')
    def test_resolve_hostname_with_url(self, mock_gethostbyname):
        """Test hostname resolution from URL"""
        mock_gethostbyname.return_value = '140.82.112.3'
        result = self.vtr.resolve_hostname('https://github.com')
        self.assertEqual(result, '140.82.112.3')
        mock_gethostbyname.assert_called_once_with('github.com')

    @patch('socket.gethostbyname')
    @patch('sys.exit')
    def test_resolve_hostname_failure(self, mock_exit, mock_gethostbyname):
        """Test hostname resolution failure"""
        mock_gethostbyname.side_effect = socket.gaierror("Name resolution failed")
        
        with patch('builtins.print') as mock_print:
            self.vtr.resolve_hostname('invalid.hostname')
            mock_print.assert_called_with("❌ Could not resolve hostname: invalid.hostname")
            mock_exit.assert_called_once_with(1)

    def test_classify_network_zone_private_networks(self):
        """Test classification of private network addresses"""
        test_cases = [
            ('10.0.0.1', 'private'),
            ('10.255.255.255', 'private'),
            ('172.16.0.1', 'private'),
            ('172.31.255.255', 'private'),
            ('192.168.1.1', 'private'),
            ('192.168.255.255', 'private'),
        ]
        
        for ip, expected_zone in test_cases:
            with self.subTest(ip=ip):
                result = self.vtr.classify_network_zone(ip)
                self.assertEqual(result, expected_zone)

    def test_classify_network_zone_special_addresses(self):
        """Test classification of special addresses"""
        test_cases = [
            ('127.0.0.1', 'localhost'),
            ('127.255.255.255', 'localhost'),
            ('100.64.0.1', 'isp_local'),
            ('169.254.1.1', 'isp_local'),
        ]
        
        for ip, expected_zone in test_cases:
            with self.subTest(ip=ip):
                result = self.vtr.classify_network_zone(ip)
                self.assertEqual(result, expected_zone)

    def test_classify_network_zone_public_internet(self):
        """Test classification of public internet addresses"""
        test_cases = [
            ('8.8.8.8', 'internet'),
            ('142.250.191.14', 'internet'),
            ('1.1.1.1', 'internet'),
        ]
        
        for ip, expected_zone in test_cases:
            with self.subTest(ip=ip):
                result = self.vtr.classify_network_zone(ip)
                self.assertEqual(result, expected_zone)

    def test_classify_network_zone_invalid_addresses(self):
        """Test classification of invalid addresses"""
        test_cases = [
            ('timeout', 'unknown'),
            ('*', 'unknown'),
            ('invalid.ip', 'unknown'),
            ('256.256.256.256', 'unknown'),
            ('192.168', 'unknown'),
        ]
        
        for ip, expected_zone in test_cases:
            with self.subTest(ip=ip):
                result = self.vtr.classify_network_zone(ip)
                self.assertEqual(result, expected_zone)

    def test_get_zone_symbol(self):
        """Test zone symbol mapping"""
        test_cases = [
            ('localhost', '🏠'),
            ('private', '🏢'),
            ('isp_local', '🌐'),
            ('internet', '☁️'),
            ('unknown', '❓'),
            ('invalid_zone', '❓'),
        ]
        
        for zone, expected_symbol in test_cases:
            with self.subTest(zone=zone):
                result = self.vtr.get_zone_symbol(zone)
                self.assertEqual(result, expected_symbol)

    def test_get_zone_color(self):
        """Test zone color mapping"""
        test_cases = [
            ('localhost', '\033[92m'),
            ('private', '\033[94m'),
            ('isp_local', '\033[93m'),
            ('internet', '\033[95m'),
            ('unknown', '\033[91m'),
            ('invalid_zone', '\033[0m'),
        ]
        
        for zone, expected_color in test_cases:
            with self.subTest(zone=zone):
                result = self.vtr.get_zone_color(zone)
                self.assertEqual(result, expected_color)

    def test_parse_traceroute_output(self):
        """Test parsing of traceroute output"""
        hops = self.vtr.parse_traceroute_output(self.sample_traceroute_output)
        
        # Should have 5 hops
        self.assertEqual(len(hops), 5)
        
        # Test first hop
        hop1 = hops[0]
        self.assertEqual(hop1['hop'], 1)
        self.assertEqual(hop1['ip'], '192.168.1.1')
        self.assertEqual(len(hop1['timings']), 3)
        self.assertAlmostEqual(hop1['avg_time'], 2.456, places=2)
        self.assertEqual(hop1['timeout_count'], 0)
        self.assertEqual(hop1['zone'], 'private')
        
        # Test timeout hop
        hop3 = hops[2]
        self.assertEqual(hop3['hop'], 3)
        self.assertEqual(hop3['ip'], 'timeout')
        self.assertEqual(len(hop3['timings']), 0)
        self.assertIsNone(hop3['avg_time'])
        self.assertEqual(hop3['timeout_count'], 3)
        
        # Test partial timeout hop
        hop4 = hops[3]
        self.assertEqual(hop4['hop'], 4)
        self.assertEqual(hop4['ip'], '172.16.1.1')
        self.assertEqual(len(hop4['timings']), 2)  # Only 2 successful timings
        self.assertEqual(hop4['timeout_count'], 1)

    def test_parse_traceroute_output_empty(self):
        """Test parsing empty traceroute output"""
        empty_output = "traceroute to example.com\n"
        hops = self.vtr.parse_traceroute_output(empty_output)
        self.assertEqual(len(hops), 0)

    @patch('subprocess.run')
    def test_run_traceroute_success(self, mock_run):
        """Test successful traceroute execution"""
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = self.sample_traceroute_output
        mock_run.return_value = mock_result
        
        with patch('builtins.print'):
            hops = self.vtr.run_traceroute('8.8.8.8')
        
        self.assertEqual(len(hops), 5)
        mock_run.assert_called_once_with(
            ['traceroute', '-n', '-w', '5', '8.8.8.8'],
            capture_output=True,
            text=True,
            timeout=60
        )

    @patch('subprocess.run')
    def test_run_traceroute_command_failure(self, mock_run):
        """Test traceroute command failure"""
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stderr = "Network unreachable"
        mock_run.return_value = mock_result
        
        with patch('builtins.print') as mock_print:
            hops = self.vtr.run_traceroute('invalid.host')
        
        self.assertEqual(len(hops), 0)
        mock_print.assert_any_call("❌ Traceroute failed: Network unreachable")

    @patch('subprocess.run')
    def test_run_traceroute_timeout(self, mock_run):
        """Test traceroute timeout"""
        mock_run.side_effect = subprocess.TimeoutExpired('traceroute', 60)
        
        with patch('builtins.print') as mock_print:
            hops = self.vtr.run_traceroute('8.8.8.8')
        
        self.assertEqual(len(hops), 0)
        mock_print.assert_any_call("❌ Traceroute timed out")

    @patch('subprocess.run')
    def test_run_traceroute_command_not_found(self, mock_run):
        """Test traceroute command not found"""
        mock_run.side_effect = FileNotFoundError("traceroute not found")
        
        with patch('builtins.print') as mock_print:
            hops = self.vtr.run_traceroute('8.8.8.8')
        
        self.assertEqual(len(hops), 0)
        mock_print.assert_any_call("❌ traceroute command not found. Please install traceroute.")

    def test_draw_ascii_header(self):
        """Test ASCII header drawing"""
        with patch('builtins.print') as mock_print:
            self.vtr.draw_ascii_header()
        
        # Should print the header
        mock_print.assert_called()
        printed_text = ''.join([call.args[0] for call in mock_print.call_args_list])
        self.assertIn('VISUAL TRACEROUTE', printed_text)
        self.assertIn('╔', printed_text)  # Box drawing character

    def test_draw_network_legend(self):
        """Test network legend drawing"""
        with patch('builtins.print') as mock_print:
            self.vtr.draw_network_legend()
        
        mock_print.assert_called()
        printed_calls = [call.args[0] for call in mock_print.call_args_list]
        printed_text = '\n'.join(printed_calls)
        
        # Check that all zone types are mentioned
        self.assertIn('🏠', printed_text)
        self.assertIn('🏢', printed_text)
        self.assertIn('🌐', printed_text)
        self.assertIn('☁️', printed_text)
        self.assertIn('❓', printed_text)

    def test_draw_hop_visualization(self):
        """Test single hop visualization"""
        hop_info = {
            'hop': 1,
            'ip': '192.168.1.1',
            'zone': 'private',
            'timings': [2.1, 2.3, 2.5],
            'avg_time': 2.3,
            'timeout_count': 0
        }
        
        with patch('builtins.print') as mock_print:
            self.vtr.draw_hop_visualization(hop_info, is_last=False)
        
        # Should print hop line and connector
        self.assertEqual(len(mock_print.call_args_list), 2)
        
        hop_line = mock_print.call_args_list[0][0][0]
        self.assertIn('192.168.1.1', hop_line)
        self.assertIn('2.3ms', hop_line)
        self.assertIn('🏢', hop_line)

    def test_draw_hop_visualization_timeout(self):
        """Test hop visualization with timeout"""
        hop_info = {
            'hop': 3,
            'ip': 'timeout',
            'zone': 'unknown',
            'timings': [],
            'avg_time': None,
            'timeout_count': 3
        }
        
        with patch('builtins.print') as mock_print:
            self.vtr.draw_hop_visualization(hop_info, is_last=True)
        
        # Should print only hop line (no connector for last hop)
        self.assertEqual(len(mock_print.call_args_list), 1)
        
        hop_line = mock_print.call_args_list[0][0][0]
        self.assertIn('*', hop_line)
        self.assertIn('timeout', hop_line)
        self.assertIn('❓', hop_line)

    def test_draw_route_table_empty(self):
        """Test route table drawing with empty hops"""
        with patch('builtins.print') as mock_print:
            self.vtr.draw_route_table([])
        
        mock_print.assert_called_with("❌ No route data to display")

    def test_draw_route_table_with_hops(self):
        """Test route table drawing with hop data"""
        hops = [
            {
                'hop': 1,
                'ip': '192.168.1.1',
                'zone': 'private',
                'timings': [2.1],
                'avg_time': 2.1,
                'timeout_count': 0
            }
        ]
        
        with patch('builtins.print') as mock_print:
            self.vtr.draw_route_table(hops)
        
        # Should print header, table content, and footer
        printed_calls = [call.args[0] for call in mock_print.call_args_list]
        printed_text = '\n'.join(printed_calls)
        
        self.assertIn('Network Route Visualization', printed_text)
        self.assertIn('┌────┬───┬─────────────────┬────────────┬─────────────────┐', printed_text)
        self.assertIn('192.168.1.1', printed_text)

    def test_draw_summary_stats_empty(self):
        """Test summary stats with empty hops"""
        with patch('builtins.print') as mock_print:
            self.vtr.draw_summary_stats([], 'test.com')
        
        # Should not print anything for empty hops
        mock_print.assert_not_called()

    def test_draw_summary_stats_with_data(self):
        """Test summary stats with hop data"""
        hops = [
            {
                'hop': 1,
                'ip': '192.168.1.1',
                'zone': 'private',
                'timings': [2.1],
                'avg_time': 2.1,
                'timeout_count': 0
            },
            {
                'hop': 2,
                'ip': 'timeout',
                'zone': 'unknown',
                'timings': [],
                'avg_time': None,
                'timeout_count': 1
            }
        ]
        
        with patch('builtins.print') as mock_print:
            self.vtr.draw_summary_stats(hops, 'test.com')
        
        printed_calls = [call.args[0] for call in mock_print.call_args_list]
        printed_text = '\n'.join(printed_calls)
        
        self.assertIn('Route Summary to test.com', printed_text)
        self.assertIn('Total Hops: 2', printed_text)
        self.assertIn('Successful: 1', printed_text)
        self.assertIn('Timeouts: 1', printed_text)

    def test_draw_summary_stats_all_timeouts(self):
        """Test summary stats with all timeouts"""
        hops = [
            {
                'hop': 1,
                'ip': 'timeout',
                'zone': 'unknown',
                'timings': [],
                'avg_time': None,
                'timeout_count': 3
            }
        ]
        
        with patch('builtins.print') as mock_print:
            self.vtr.draw_summary_stats(hops, 'test.com')
        
        printed_calls = [call.args[0] for call in mock_print.call_args_list]
        printed_text = '\n'.join(printed_calls)
        
        self.assertIn('All hops timed out', printed_text)

    def test_draw_ascii_path_empty(self):
        """Test ASCII path drawing with empty hops"""
        with patch('builtins.print') as mock_print:
            self.vtr.draw_ascii_path([])
        
        # Should not print anything for empty hops
        mock_print.assert_not_called()

    def test_draw_ascii_path_with_hops(self):
        """Test ASCII path drawing with hop data"""
        hops = [
            {
                'hop': 1,
                'zone': 'private',
                'avg_time': 2.1
            },
            {
                'hop': 2,
                'zone': 'internet',
                'avg_time': 150.0  # Slow connection
            },
            {
                'hop': 3,
                'zone': 'unknown',
                'avg_time': None  # Timeout
            }
        ]
        
        with patch('builtins.print') as mock_print:
            self.vtr.draw_ascii_path(hops)
        
        printed_calls = [call.args[0] for call in mock_print.call_args_list]
        printed_text = '\n'.join(printed_calls)
        
        self.assertIn('Simplified Path Diagram', printed_text)
        self.assertIn('YOU', printed_text)
        self.assertIn('🏢', printed_text)  # Private zone
        self.assertIn('☁️', printed_text)  # Internet zone
        self.assertIn('❓', printed_text)  # Unknown zone
        self.assertIn('═══', printed_text)  # Slow connection indicator
        self.assertIn('┅┅┅', printed_text)  # Timeout indicator

    @patch.object(VisualTraceroute, 'draw_summary_stats')
    @patch.object(VisualTraceroute, 'draw_ascii_path')
    @patch.object(VisualTraceroute, 'draw_route_table')
    @patch.object(VisualTraceroute, 'run_traceroute')
    @patch.object(VisualTraceroute, 'draw_network_legend')
    @patch.object(VisualTraceroute, 'resolve_hostname')
    @patch.object(VisualTraceroute, 'draw_ascii_header')
    def test_run_success(self, mock_header, mock_resolve, mock_legend, 
                        mock_traceroute, mock_table, mock_path, mock_stats):
        """Test successful run execution"""
        mock_resolve.return_value = '8.8.8.8'
        mock_traceroute.return_value = [{'hop': 1, 'ip': '8.8.8.8'}]
        
        with patch('builtins.print'):
            self.vtr.run('google.com')
        
        # Verify all methods were called
        mock_header.assert_called_once()
        mock_resolve.assert_called_once_with('google.com')
        mock_legend.assert_called_once()
        mock_traceroute.assert_called_once_with('8.8.8.8')
        mock_table.assert_called_once()
        mock_path.assert_called_once()
        mock_stats.assert_called_once()

    @patch.object(VisualTraceroute, 'run_traceroute')
    @patch.object(VisualTraceroute, 'resolve_hostname')
    @patch.object(VisualTraceroute, 'draw_ascii_header')
    def test_run_no_hops(self, mock_header, mock_resolve, mock_traceroute):
        """Test run execution with no traceroute data"""
        mock_resolve.return_value = '8.8.8.8'
        mock_traceroute.return_value = []
        
        with patch('builtins.print') as mock_print:
            self.vtr.run('google.com')
        
        mock_print.assert_any_call("❌ No traceroute data available")


class TestMainFunction(unittest.TestCase):
    """Test cases for main function and argument parsing"""
    
    @patch('visual_traceroute.VisualTraceroute')
    @patch('sys.argv', ['visual_traceroute.py', 'google.com'])
    def test_main_basic_usage(self, mock_vtr_class):
        """Test main function with basic arguments"""
        mock_vtr = MagicMock()
        mock_vtr_class.return_value = mock_vtr
        
        from visual_traceroute import main
        main()
        
        mock_vtr_class.assert_called_once()
        mock_vtr.run.assert_called_once_with('google.com')
        self.assertEqual(mock_vtr.max_hops, 30)
        self.assertEqual(mock_vtr.timeout, 5)

    @patch('visual_traceroute.VisualTraceroute')
    @patch('sys.argv', ['visual_traceroute.py', 'test.com', '--max-hops', '20', '--timeout', '3'])
    def test_main_with_options(self, mock_vtr_class):
        """Test main function with custom options"""
        mock_vtr = MagicMock()
        mock_vtr_class.return_value = mock_vtr
        
        from visual_traceroute import main
        main()
        
        mock_vtr_class.assert_called_once()
        mock_vtr.run.assert_called_once_with('test.com')
        self.assertEqual(mock_vtr.max_hops, 20)
        self.assertEqual(mock_vtr.timeout, 3)

    @patch('visual_traceroute.VisualTraceroute')
    @patch('sys.exit')
    def test_main_keyboard_interrupt(self, mock_exit, mock_vtr_class):
        """Test main function handling keyboard interrupt"""
        mock_vtr = MagicMock()
        mock_vtr.run.side_effect = KeyboardInterrupt()
        mock_vtr_class.return_value = mock_vtr
        
        with patch('sys.argv', ['visual_traceroute.py', 'google.com']):
            with patch('builtins.print') as mock_print:
                from visual_traceroute import main
                main()
        
        mock_print.assert_called_with("\n\n❌ Traceroute interrupted by user")
        mock_exit.assert_called_once_with(1)

    @patch('visual_traceroute.VisualTraceroute')
    @patch('sys.exit')
    def test_main_exception_handling(self, mock_exit, mock_vtr_class):
        """Test main function handling general exceptions"""
        mock_vtr = MagicMock()
        mock_vtr.run.side_effect = Exception("Test error")
        mock_vtr_class.return_value = mock_vtr
        
        with patch('sys.argv', ['visual_traceroute.py', 'google.com']):
            with patch('builtins.print') as mock_print:
                from visual_traceroute import main
                main()
        
        mock_print.assert_called_with("\n❌ Error: Test error")
        mock_exit.assert_called_once_with(1)


class TestIntegration(unittest.TestCase):
    """Integration tests for complete workflows"""
    
    @patch('subprocess.run')
    @patch('socket.gethostbyname')
    def test_complete_workflow(self, mock_gethostbyname, mock_run):
        """Test complete traceroute workflow"""
        # Setup mocks
        mock_gethostbyname.return_value = '8.8.8.8'
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = """traceroute to 8.8.8.8 (8.8.8.8), 30 hops max, 60 byte packets
 1  192.168.1.1  2.123 ms  2.456 ms  2.789 ms
 2  8.8.8.8  25.123 ms  25.456 ms  25.789 ms"""
        mock_run.return_value = mock_result
        
        vtr = VisualTraceroute()
        
        # Capture all output
        with patch('builtins.print') as mock_print:
            vtr.run('google.com')
        
        # Verify the workflow executed
        mock_gethostbyname.assert_called_once_with('google.com')
        mock_run.assert_called_once()
        
        # Check that output was generated
        self.assertTrue(len(mock_print.call_args_list) > 0)
        
        # Verify some key output elements
        printed_text = '\n'.join([call.args[0] for call in mock_print.call_args_list])
        self.assertIn('VISUAL TRACEROUTE', printed_text)
        self.assertIn('google.com (8.8.8.8)', printed_text)


if __name__ == '__main__':
    # Run tests with verbose output
    unittest.main(verbosity=2)