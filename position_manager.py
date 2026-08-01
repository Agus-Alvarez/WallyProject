#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Position Manager - Manages predefined robot positions
Loads positions from positions.json and provides access
"""

import json
import os
import logging 

# Inicializa el logger para este módulo
logger = logging.getLogger(__name__)

class PositionManager:
    def __init__(self, config_file='positions.json', default_positions=None):
        """Initialize position manager"""
        self.config_file = config_file
        self.default_positions_config = default_positions
        self.positions = {}
        self.load_positions()
        logger.info(f"Position manager initialized with file: {self.config_file}")
    
    def load_positions(self):
        """Load positions from JSON file"""
        if not os.path.exists(self.config_file):
            logger.warning(f"{self.config_file} not found. Creating default positions.")
            self._create_default_positions()
            return
        
        try:
            with open(self.config_file, 'r') as f:
                self.positions = json.load(f)
            logger.info(f"Loaded {len(self.positions)} positions from {self.config_file}")
        except Exception as e:
            logger.error(f"Error loading positions: {e}. Creating defaults.", exc_info=True)
            self._create_default_positions()
    
    def _create_default_positions(self):
        """Create default positions if file doesn't exist"""
        if self.default_positions_config:
            logger.info("Using default positions from config")
            self.positions = self.default_positions_config
        else:
            logger.warning("Using hardcoded default positions (fallback)")
            self.positions = {
                "home": {"x": 200, "y": 0, "z": 200, "description": "Home position"},
                "pen": {"x": 300, "y": 200, "z": 100, "description": "Pen holder"},
                "ball": {"x": 250, "y": 100, "z": 100, "description": "Ball location"},
                "user": {"x": 526, "y": -247, "z": 282, "description": "User hand"},
                "writing_area": {"x": 250, "y": 100, "z": 85, "description": "Writing area"}
            }
        self._save_positions() 
    
    def get_position(self, position_name):
        """
        Get position coordinates by name
        """
        if position_name not in self.positions:
            logger.warning(f"Position '{position_name}' not found")
            return None
        
        pos = self.positions[position_name]
        return { 'x': pos['x'], 'y': pos['y'], 'z': pos['z'] }
    
    def get_position_with_description(self, position_name):
        """Get position with description"""
        if position_name not in self.positions:
            return None
        return self.positions[position_name]
    
    def list_positions(self):
        """Get list of all available positions"""
        return list(self.positions.keys())
    
    def get_all_positions(self):
        """Get all positions with details"""
        return self.positions
    
    def get_position_info(self):
        """Get formatted info about all positions for LLM"""
        info = "Available positions:\n"
        for name, data in self.positions.items():
            info += f"- {name}: ({data['x']}, {data['y']}, {data['z']}) - {data['description']}\n"
        return info

    def get_workspace_limits_info(self):
        """Get formatted info about workspace limits for LLM"""
        info = "Available workspace limits:\n"
        info += "- X-axis: 50 to 700\n"
        info += "- Y-axis: -500 to 500\n"
        info += "- Z-axis: 0 to 500\n"
        return info

    def position_exists(self, position_name):
        """Check if position exists"""
        return position_name in self.positions
    
    def get_position_coordinates_list(self, position_name):
        """Get position as list [x, y, z, roll, pitch, yaw] for arm"""
        if position_name not in self.positions:
            return None
        
        pos = self.positions[position_name]
        # Return with default rotation (180, 0, 0)
        return [pos['x'], pos['y'], pos['z'], 180, 0, 0]
    
    def add_position(self, name, x, y, z, description="Custom position"):
        """Add a new position to the manager"""
        if name in self.positions:
            logger.warning(f"Position '{name}' already exists, will be overwritten")
        
        self.positions[name] = { 'x': x, 'y': y, 'z': z, 'description': description }
        self._save_positions()
        logger.info(f"Position '{name}' added successfully")
        return True
    
    def delete_position(self, name):
        """Delete a position from the manager"""
        protected = ['home', 'pen', 'ball', 'user', 'writing_area']
        
        if name in protected:
            logger.error(f"Cannot delete protected position '{name}'")
            return False
        
        if name not in self.positions:
            logger.error(f"Position '{name}' not found for deletion")
            return False
        
        del self.positions[name]
        self._save_positions()
        logger.info(f"Position '{name}' deleted successfully")
        return True
    
    def _save_positions(self):
        """Save positions to JSON file"""
        try:
            with open(self.config_file, 'w') as f:
                json.dump(self.positions, f, indent=2)
            logger.info(f"Positions saved to {self.config_file}")
        except Exception as e:
            logger.error(f"Error saving positions: {e}", exc_info=True)


    def is_position_safe(self, x, y, z):
        """Check if position is within safe workspace limits"""
        if not (50 <= x <= 700):
            logger.warning(f"SAFETY: X={x} out of range (50-700)")
            return False
        if not (-500 <= y <= 500):
            logger.warning(f"SAFETY: Y={y} out of range (-500 to 500)")
            return False
        if not (0 <= z <= 500):
            logger.warning(f"SAFETY: Z={z} out of range (0-500)")
            return False
        
        logger.debug(f"SAFETY: Position ({x}, {y}, {z}) is within safe limits")
        return True
    
    def sanitize_position_name(self, name):
        """Sanitize position name to valid format"""
        name = name.lower()
        name = name.replace(' ', '_').replace('-', '_')
        
        name = ''.join(c for c in name if c.isalnum() or c == '_')

        if name and name[0].isdigit():
            name = 'pos_' + name

        name = name[:30]
        return name
    
    def print_all_positions(self):
        """Print all positions to console (using logger)"""
        logger.info("\n" + "="*60 + "\nKNOWN POSITIONS\n" + "="*60)
        
        protected = ['home', 'pen', 'ball', 'user', 'writing_area']
        
        logger.info("\nPredefined positions:")
        for name, data in self.positions.items():
            if name in protected:
                logger.info(f"{name:15} X:{data['x']:4} Y:{data['y']:5} Z:{data['z']:4} - {data['description']}")
        
        custom_positions = {k: v for k, v in self.positions.items() if k not in protected}
        if custom_positions:
            logger.info("\nCustom positions:")
            for name, data in custom_positions.items():
                logger.info(f"{name:15} X:{data['x']:4} Y:{data['y']:5} Z:{data['z']:4} - {data['description']}")
        
        logger.info("="*60 + "\n")