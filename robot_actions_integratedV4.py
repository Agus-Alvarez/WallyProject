#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Robot Actions - xArm control and writing actions
Handles: connection, writing text, commands execution, and complete tasks
"""

from xarm.wrapper import XArmAPI
import time
import os
import sys
import traceback
import logging

logger = logging.getLogger(__name__)

try:
    from visualization_simple import visualize_writing, visualize_writing_sphere
    VISUALIZATION_AVAILABLE = True
except ImportError:
    VISUALIZATION_AVAILABLE = False
    logger.warning("Visualization module not available")

sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'python'))
from lettres_1x1 import *
from position_manager import PositionManager

class RobotError(Exception):
    """Custom exception for critical robot failures."""
    pass

class RobotController:
    def __init__(self, ip='127.0.0.1', port=502, robot_config=None):
        """Initialize robot controller"""
        logger.info("Initializing robot controller...")
        self.ip = ip
        self.port = port
        self.arm = XArmAPI(ip, baud_checkset=False, check_joint_limit=False)
        self.is_connected = False
        
        if robot_config:
            self.writing_config = robot_config.get('writing')
            positions_file = robot_config.get('positions_file', 'positions.json')
            default_positions = robot_config.get('default_positions')
        else:
            logger.warning("No robot_config provided, using fallback defaults.")
            self.writing_config = self._get_default_writing_config()
            positions_file = 'positions.json'
            default_positions = None
        
        self.position_manager = PositionManager(
            config_file=positions_file,
            default_positions=default_positions
        )

        self.letter_points = self.load_letter_points()
        self.enable_visualization = False

        logger.info("Robot controller initialized")
    
    def _get_default_writing_config(self):
        """Configure writing parameters (fallback)"""
        logger.warning("Using hardcoded default writing config")
        return {
            'writing_height': 85, 'lift_height': 105, 'start_x': 250, 'start_y': 100,
            'letter_width': 25, 'letter_height': 20, 'writing_speed': 30, 'move_speed': 100
        }
    
    def load_letter_points(self):
        """Load letter definitions from lettres_1x1.py"""
        letters = {}
        for letter in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
            point_name = f"{letter}_points"
            if point_name in globals():
                letters[letter] = globals()[point_name]
        logger.debug(f"Loaded {len(letters)} letter definitions.")
        return letters
    
    def connect(self):
        """Connect to xArm robot. Raises RobotError on failure."""
        try:
            logger.info(f"Connecting to robot at {self.ip}:{self.port}...")
            self.arm.connect()
            self.arm.motion_enable(enable=True)
            self.arm.set_mode(0)
            self.arm.set_state(state=0)
            self.is_connected = True
            logger.info("Robot connected successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to robot: {e}", exc_info=True)
            self.is_connected = False
            raise RobotError(f"Failed to connect to robot: {e}")
    
    def disconnect(self):
        """Disconnect robot"""
        try:
            if self.is_connected:
                self.arm.disconnect()
                self.is_connected = False
                logger.info("Robot disconnected")
        except Exception as e:
            logger.warning(f"Warning during robot disconnect: {e}")
    
    def write_text(self, text):
        """Write text using robotic arm. Returns True/False for action status."""
        if not self.is_connected:
            raise RobotError("Robot not connected. Cannot write text.")
        
        logger.info(f"Writing text: {text}")
        try:
            self.go_to_start_position()
            current_x = self.writing_config['start_x']
            current_y = self.writing_config['start_y']
            
            for char in text.upper():
                if char == ' ':
                    current_x += self.writing_config['letter_width'] * 1.5
                    continue
                if char in self.letter_points:
                    self.write_letter(char, current_x, current_y)
                else:
                    logger.warning(f"Character '{char}' not defined, writing simple line.")
                    self.write_simple_line(current_x, current_y)
                current_x += self.writing_config['letter_width']
                time.sleep(0.05)
            
            self.lift_pen(current_x, current_y)

            if self.enable_visualization:
                try:
                    logger.info("Generating post-execution visualization...")
                    # Usar proyección esférica si existe la config, sino plana
                    ball_radius = self.writing_config.get('ball_radius', 20)
                    
                    visualize_writing_sphere(
                        text=text,
                        letter_points_dict=self.letter_points,
                        writing_config=self.writing_config,
                        ball_radius=ball_radius
                    )
                except Exception as viz_error:
                    logger.warning(f"Visualization failed (non-critical): {viz_error}")
        
            logger.info("Text writing completed")
            return True
        except Exception as e:
            logger.error(f"Error during write_text: {e}", exc_info=True)
            return False
    
    def go_to_start_position(self):
        """Move to writing start position"""
        if not self.is_connected:
            raise RobotError("Robot not connected.")
        start_pos = [
            self.writing_config['start_x'], self.writing_config['start_y'],
            self.writing_config['lift_height'], 180, 0, 0
        ]
        logger.info("Moving to writing start position...")
        self.arm.set_position(*start_pos, speed=self.writing_config['move_speed'], wait=True)
    
    def write_letter(self, letter, base_x, base_y):
        """Write specific letter using defined points"""
        if not self.is_connected:
            raise RobotError("Robot not connected.")
        if letter not in self.letter_points:
            return
        logger.debug(f"Writing letter: {letter}")
        points = self.letter_points[letter]
        config = self.writing_config
        for point in points:
            z_control, x_norm, y_norm = point
            real_x = base_x + (x_norm * config['letter_width'])
            real_y = base_y + (y_norm * config['letter_height'])
            real_z = config['lift_height'] if z_control == -1 else config['writing_height']
            try:
                self.arm.set_position(
                    real_x, real_y, real_z, 180, 0, 0,
                    speed=config['writing_speed'], wait=True
                )
                time.sleep(0.05)
            except Exception as e:
                logger.error(f"Error moving to point {point} for letter {letter}: {e}")
    
    def write_simple_line(self, x, y):
        """Write simple line for undefined letters"""
        if not self.is_connected:
            raise RobotError("Robot not connected.")
        config = self.writing_config
        try:
            logger.debug("Writing simple line...")
            self.arm.set_position(x, y, config['lift_height'], 180, 0, 0, speed=config['writing_speed'], wait=True)
            self.arm.set_position(x, y, config['writing_height'], 180, 0, 0, speed=config['writing_speed'], wait=True)
            self.arm.set_position(x, y + config['letter_height'], config['writing_height'], 180, 0, 0, speed=config['writing_speed'], wait=True)
            self.arm.set_position(x, y + config['letter_height'], config['lift_height'], 180, 0, 0, speed=config['writing_speed'], wait=True)
        except Exception as e:
            logger.error(f"Error writing simple line: {e}", exc_info=True)
    
    def lift_pen(self, x, y):
        """Lift pen at specific position"""
        if not self.is_connected:
            raise RobotError("Robot not connected.")
        try:
            logger.debug("Lifting pen...")
            self.arm.set_position(
                x, y, self.writing_config['lift_height'],
                180, 0, 0, speed=self.writing_config['move_speed'], wait=True
            )
        except Exception as e:
            logger.error(f"Error lifting pen: {e}")
    
    def execute_command(self, command):
        """Execute basic robot commands. Returns True/False for action status."""
        if not self.is_connected:
            raise RobotError("Robot not connected. Cannot execute command.")
        logger.debug(f"Executing command: '{command}'")
        try:
            if command == 'home':
                return self.go_home()
            elif command == 'status':
                return self.get_status() is not None
            elif command == 'demo':
                return self.run_demo()
            elif command.startswith('go_to_'):
                position_name = command.replace('go_to_', '')
                logger.debug(f"Extracted position name: '{position_name}'")
                return self.go_to(position_name)
            else:
                logger.warning(f"Unknown command '{command}'")
                return False
        except Exception as e:
            logger.exception(f"Error executing command '{command}'")
            return False
    
    def go_to(self, position_name):
        """Move to a named position. Returns True/False for action status."""
        if not self.is_connected:
            raise RobotError("Robot not connected. Cannot go_to position.")
        logger.info(f"Moving to position: {position_name}")
        try:
            position_coords = self.position_manager.get_position_coordinates_list(position_name)
            if position_coords is None:
                logger.error(f"Position '{position_name}' not found in PositionManager")
                return False
            logger.info(f"Moving to {position_name}: {position_coords[:3]}")
            self.arm.set_position(*position_coords, speed=self.writing_config['move_speed'], wait=True)
            logger.info(f"Position '{position_name}' reached")
            return True
        except Exception as e:
            logger.error(f"Error moving to position {position_name}: {e}", exc_info=True)
            return False
    
    def go_home(self):
        """Move to home position. Returns True/False for action status."""
        logger.info("Moving to home position...")
        return self.go_to("home")
    
    def get_status(self):
        """Get robot status and position. Returns dict or None."""
        if not self.is_connected:
            raise RobotError("Robot not connected. Cannot get status.")
        try:
            code, position = self.arm.get_position()
            if code == 0:
                pos_dict = { 'x': int(position[0]), 'y': int(position[1]), 'z': int(position[2]) }
                logger.info(f"Robot position - X: {pos_dict['x']}, Y: {pos_dict['y']}, Z: {pos_dict['z']}")
                return pos_dict  
            else:
                logger.warning(f"Could not get robot position (API code: {code})")
                return None
        except Exception as e:
            logger.error(f"Error getting robot status: {e}", exc_info=True)
            return None
        
    def get_joint_status(self):
        """Get robot status and joint angles. Returns dict or None."""
        if not self.is_connected:
            raise RobotError("Robot not connected. Cannot get joint angles.")
        try:
            code, angles = self.arm.get_servo_angle()
            if code == 0:
                joint_dict = {
                    'j1': round(angles[0], 1), 'j2': round(angles[1], 1), 'j3': round(angles[2], 1),
                    'j4': round(angles[3], 1), 'j5': round(angles[4], 1), 'j6': round(angles[5], 1)
                }
                logger.info(f"Robot joints: {joint_dict}")
                return joint_dict  
            else:
                logger.warning(f"Could not get robot joint angles (API code: {code})")
                return None
        except Exception as e:
            logger.error(f"Error getting robot joint status: {e}", exc_info=True)
            return None
        
    def run_demo(self):
        """Run basic demonstration. Returns True/False for action status."""
        if not self.is_connected:
            raise RobotError("Robot not connected.")
        logger.info("Starting demo...")
        try:
            return self.write_text("HI")
        except Exception as e:
            logger.error(f"Error in demo: {e}", exc_info=True)
            return False

class TaskExecutor(RobotController):
    def __init__(self, ip='127.0.0.1', port=502, robot_config=None, enable_visualization=False):
        super().__init__(ip, port, robot_config)
        self.enable_visualization = enable_visualization and VISUALIZATION_AVAILABLE

        if self.enable_visualization:
            logger.info("✓ Visualization system enabled")   

    def execute_full_task(self, text_to_write):
        """
        Execute complete task sequence.
        Raises RobotError on failure. Returns True on success.
        """
        if not self.is_connected:
            raise RobotError("Robot not connected. Cannot execute full task.")
        logger.info("Starting full task...")
        try:
            logger.info("TASK: Moving to pen position...")
            if not self.go_to("pen"): raise RobotError("Failed to go to pen")
            logger.info("TASK: Pen picked up (simulated)")
            
            logger.info(f"TASK: Writing '{text_to_write}' on ball...")
            if not self.go_to("writing_area"): raise RobotError("Failed to go to writing_area")
            if not self.write_text(text_to_write): raise RobotError("Failed to write text")
            
            logger.info("TASK: Moving to pen position to put it down...")
            if not self.go_to("pen"): raise RobotError("Failed to return to pen")
            logger.info("TASK: Pen put down (simulated)")
            
            logger.info("TASK: Moving to ball position...")
            if not self.go_to("ball"): raise RobotError("Failed to go to ball")
            logger.info("TASK: Ball picked up (simulated)")
            
            logger.info("TASK: Moving to user position to deliver ball...")
            if not self.go_to("user"): raise RobotError("Failed to go to user")
            logger.info("TASK: Ball delivered to user")
            
            logger.info("Full task completed successfully")
            return True
        except Exception as e:
            logger.error(f"Error during full task: {e}", exc_info=True)
            raise RobotError(f"Failed during full task: {e}")

    def execute_sequence(self, position_list):
        """
        Execute a sequence of go_to movements.
        Returns True if successful, False if any movement fails.
        """
        if not self.is_connected:
            raise RobotError("Robot not connected. Cannot execute sequence.")
        logger.info(f"Executing movement sequence: {position_list}")
        try:
            for position_name in position_list:
                logger.info(f"SEQ: Moving to {position_name}...")
                success = self.go_to(position_name)
                if not success:
                    logger.error(f"SEQ: Failed to move to {position_name}. Aborting sequence.")
                    return False
                logger.info(f"SEQ: Arrived at {position_name}.")
                time.sleep(0.5) 
            logger.info("Movement sequence completed successfully.")
            return True
        except Exception as e:
            logger.error(f"Error during sequence execution: {e}", exc_info=True)
            return False