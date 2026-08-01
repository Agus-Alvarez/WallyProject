#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Command Logger - Tracks command history and statistics
"""

from datetime import datetime
import json
import os

class CommandLogger:
    def __init__(self, log_file='command_history.json'):
        """Initialize command logger"""
        self.log_file = log_file
        self.commands = []
        self.load_history()
        print("Command logger initialized")
    
    def load_history(self):
        """Load command history from file"""
        if os.path.exists(self.log_file):
            try:
                with open(self.log_file, 'r') as f:
                    self.commands = json.load(f)
                print(f"Loaded {len(self.commands)} commands from history")
            except Exception as e:
                print(f"ERROR loading history: {e}")
                self.commands = []
        else:
            self.commands = []
    
    def save_history(self):
        """Save command history to file"""
        try:
            with open(self.log_file, 'w') as f:
                json.dump(self.commands, f, indent=2)
        except Exception as e:
            print(f"ERROR saving history: {e}")
    
    def log_command(self, user_input, llm_response, execution_result, confidence=0.0):
        """
        Log a command execution
        
        Args:
            user_input: What user said
            llm_response: LLM's JSON response
            execution_result: Success/Failure/Skipped
            confidence: LLM confidence (0-1)
        """
        entry = {
            'timestamp': datetime.now().isoformat(),
            'user_input': user_input,
            'action': llm_response.get('action'),
            'data': llm_response.get('data'),
            'llm_response_text': llm_response.get('response'),
            'execution_result': execution_result,
            'confidence': confidence
        }
        
        self.commands.append(entry)
        self.save_history()
        
        print(f"LOGGED: {llm_response.get('action')} - {execution_result}")
    
    def get_statistics(self):
        """Calculate statistics from command history"""
        if not self.commands:
            return {
                'total_commands': 0,
                'success_rate': 0,
                'action_breakdown': {},
                'common_inputs': []
            }
        
        total = len(self.commands)
        successful = len([c for c in self.commands if c['execution_result'] == 'Success'])
        
        # Action breakdown
        action_breakdown = {}
        for cmd in self.commands:
            action = cmd['action']
            action_breakdown[action] = action_breakdown.get(action, 0) + 1
        
        # Most common inputs
        input_freq = {}
        for cmd in self.commands:
            inp = cmd['user_input'][:30]  # First 30 chars
            input_freq[inp] = input_freq.get(inp, 0) + 1
        
        common_inputs = sorted(input_freq.items(), key=lambda x: x[1], reverse=True)[:5]
        
        return {
            'total_commands': total,
            'successful_commands': successful,
            'success_rate': round((successful / total) * 100, 1),
            'action_breakdown': action_breakdown,
            'common_inputs': common_inputs,
            'avg_confidence': round(sum(c.get('confidence', 0) for c in self.commands) / total, 2)
        }
    
    def get_recent_commands(self, count=5):
        """Get recent commands"""
        return self.commands[-count:]
    
    def get_failed_commands(self):
        """Get commands that failed"""
        return [c for c in self.commands if c['execution_result'] == 'Failed']
    
    def get_command_by_action(self, action):
        """Get all commands of specific action type"""
        return [c for c in self.commands if c['action'] == action]
    
    def export_report(self, filename='report.txt'):
        """Export statistics report"""
        stats = self.get_statistics()
        
        report = f"""
COMMAND EXECUTION REPORT
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

STATISTICS:
- Total Commands: {stats['total_commands']}
- Successful: {stats['successful_commands']}
- Success Rate: {stats['success_rate']}%
- Average Confidence: {stats['avg_confidence']}

ACTION BREAKDOWN:
"""
        for action, count in stats['action_breakdown'].items():
            report += f"  {action}: {count}\n"
        
        report += f"\nCOMMON INPUTS:\n"
        for inp, freq in stats['common_inputs']:
            report += f"  '{inp}' - {freq} times\n"
        
        report += f"\nFAILED COMMANDS:\n"
        failed = self.get_failed_commands()
        for cmd in failed[-10:]:  # Last 10 failures
            report += f"  Input: '{cmd['user_input']}'\n"
            report += f"  Action: {cmd['action']}\n"
            report += f"  Timestamp: {cmd['timestamp']}\n\n"
        
        try:
            with open(filename, 'w') as f:
                f.write(report)
            print(f"Report exported to {filename}")
        except Exception as e:
            print(f"ERROR exporting report: {e}")
        
        return report
    
    def print_statistics(self):
        """Print statistics to console"""
        stats = self.get_statistics()
        
        print("\n" + "="*60)
        print("COMMAND STATISTICS")
        print("="*60)
        print(f"Total Commands: {stats['total_commands']}")
        print(f"Successful: {stats['successful_commands']}/{stats['total_commands']}")
        print(f"Success Rate: {stats['success_rate']}%")
        print(f"Average Confidence: {stats['avg_confidence']}")
        print(f"\nAction Breakdown:")
        for action, count in stats['action_breakdown'].items():
            print(f"  {action}: {count}")
        print("="*60 + "\n")