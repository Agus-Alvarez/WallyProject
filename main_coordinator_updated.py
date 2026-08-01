#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Wally - Main Coordinator with GUI and Multi-language Support
Manages interaction between voice and robot actions with graphical interface
"""

from dotenv import load_dotenv
load_dotenv()

import time
import threading
import traceback
import json
import os
import logging  
import sys  
import pygame    

from voice_handler_updated import VoiceProcessor, VoiceError
from robot_actions_integratedV4 import RobotController, TaskExecutor, RobotError

from wally_gui_updated import WallyGUIIntegrator
from language_manager import LanguageManager
from command_logger import CommandLogger


def setup_logging():
    """Configura el sistema de logging para consola y archivo."""
    logging.basicConfig(
        level=logging.INFO,  
        format='%(asctime)s - %(name)-25s - %(levelname)-8s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
        handlers=[
            logging.FileHandler("wally.log", mode='w'),  
            logging.StreamHandler(sys.stdout)         
        ]
    )
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("faster_whisper").setLevel(logging.WARNING)

logger = logging.getLogger(__name__)

def load_config(config_file='config.json'):
    """Load configuration from JSON file."""
    if not os.path.exists(config_file):
        logger.critical(f"CRITICAL: {config_file} not found. Please create it.")
        raise FileNotFoundError(f"CRITICAL: {config_file} not found. Please create it.")
    try:
        with open(config_file, 'r') as f:
            config = json.load(f)
        logger.info(f"Configuration loaded from {config_file}")
        return config
    except Exception as e:
        logger.critical(f"CRITICAL: Error loading {config_file}: {e}", exc_info=True)
        raise

class WallyCoordinator:
    def __init__(self):
        """Initialize Wally's main coordinator"""
        logger.info("Starting Wally - Intelligent Writing Robot")
        logger.info("=" * 60)
        
        # --- Carga de Configuración ---
        self.config = load_config()
        
        # Initialize language manager
        self.language_manager = LanguageManager()
        
        # Initialize GUI FIRST
        logger.info("Initializing GUI...")
        self.gui_integrator = WallyGUIIntegrator()
        self.gui_integrator.set_language_callback(self.on_language_change)
        self.gui_integrator.set_listen_callback(self.trigger_listening_session)
        self.gui = self.gui_integrator.start_gui()
        time.sleep(1)
        
        # Initialize command logger AFTER GUI
        logger.info("Initializing command logger (for stats)...")
        self.logger = CommandLogger()
        
        # Initialize modules
        logger.info("Initializing voice system...")
        self.voice = VoiceProcessor(gui=self.gui, config=self.config['voice'])
        
        logger.info("Initializing robot controller...")
        robot_config = self.config['robot']
        self.robot = TaskExecutor(
            ip=robot_config['ip'], 
            port=robot_config['port'], 
            robot_config=robot_config,
            enable_visualization=True
        )
        
        logger.info("Connecting Position Manager to Language Managers...")
        self.language_manager.set_position_manager(self.robot.position_manager)
        self.voice.language_manager.set_position_manager(self.robot.position_manager)     
        
        # System state
        self.running = False
        self.is_listening = False
        self.pending_confirmation = False
        self.pending_action = None
        
        logger.info("Wally system initialized successfully")
        logger.info("=" * 60)
    
    def on_language_change(self, language_code):
        """Callback for language changes from GUI"""
        logger.info(f"Language change requested: {language_code}")
        
        self.language_manager.set_language(language_code)
        
        if self.voice:
            self.voice.set_language(language_code)
        
        language_name = self.language_manager.get_language_name(language_code)
        logger.info(f"Language changed to: {language_name}")
    
    def startup_sequence(self):
        """System startup sequence"""
        try:
            logger.info("Starting robot connection sequence...")
            
            try:
                self.robot.connect()
                logger.info("Robot connected successfully")
                self.gui.set_robot_status(True)
            except RobotError as e:
                logger.warning(f"Robot connection failed: {e} - conversation mode only")
                self.gui.set_robot_status(False)
            
            logger.info("System ready")
            self.show_instructions()
            self.gui.show_startup_complete()

            # Saludo inicial en inglés (idioma por defecto en arranque).
            # speak() es no-bloqueante: el TTS Worker lo procesa en su propio hilo.
            try:
                self.voice.speak("Hello! I'm Wally. Press the button to talk to me.")
            except Exception as e:
                logger.warning(f"Could not speak startup greeting: {e}")

            return True
            
        except Exception as e:
            logger.error(f"ERROR during startup: {e}", exc_info=True)
            return False
    
    def show_instructions(self):
        """Show instructions in console"""
        logger.info("\n" + "="*30 + " SYSTEM INSTRUCTIONS " + "="*30 +
                    "\n- Press button in GUI to talk to Wally" +
                    "\n- Say 'write [name]' to write names" +
                    "\n- Chat normally for conversation" +
                    "\n- Say 'goodbye' to exit" +
                    "\n" + "="*81)
    
    def main_loop(self):
        """Main loop - passive, waiting for closure"""
        self.running = True
        logger.info("System ready - waiting for user interaction (Press Ctrl+C to exit)")

        try:
            while self.running:
                time.sleep(0.5)
        except KeyboardInterrupt:
            logger.info("\nShutdown initiated by user (Ctrl+C)")
            self.running = False

    
    def execute_action(self, voice_result):
        """Execute action based on voice processing result"""
        action = voice_result.get('action')
        data = voice_result.get('data')
        response_from_llm = voice_result.get('response')
        confidence = voice_result.get('confidence', 0.5)

        logger.debug(f"Executing action: action='{action}', data='{data}'")

        try:
            confirmation_msg = self._get_confirmation_message(action, data)
            self.gui.add_action_message(f"Confirmation: {confirmation_msg}")
            logger.info(f"CONFIRMATION_NEEDED: {confirmation_msg}")
            
            self._execute_confirmed_action(voice_result, confidence)
            
        except Exception as e:
            logger.error(f"Error during execute_action wrapper: {e}", exc_info=True)
            self.gui.add_action_message(f"Error: {str(e)[:50]}")
            confidence = voice_result.get('confidence', 0.5)

            self.logger.log_command(
                voice_result.get('original_text', 'Unknown'),
                voice_result,
                'Failed',
                confidence
            )
    
    def _get_confirmation_message(self, action, data):

        if action == 'write_name':
            name = data if data else "un nombre desconocido"
            return f"I will write '{name}' on the ball"
        elif action == 'list_positions':
            return "I will show you my known positions"
        elif action == 'save_position':
            if isinstance(data, dict):
                name = data.get('name', 'unknown')
                x, y, z = data.get('x', 0), data.get('y', 0), data.get('z', 0)
                return f"I will save position '{name}' at ({x}, {y}, {z})"
            return "I will save a position"
        elif action == 'save_current_position':
            name = data if isinstance(data, str) else 'unknown'
            return f"I will save current position as '{name}'"
        elif action == 'delete_position':
            name = data if isinstance(data, str) else 'unknown'
            return f"I will delete position '{name}'"
        elif action == 'robot_command':
            cmd = data if isinstance(data, str) else data.get('command', 'unknown')
            return f"I will execute command: {cmd}"
        elif action == 'conversation':
            return "Starting conversation"
        elif action == 'quit':
            return "Ending session"
        else:
            return f"Executing action: {action}"
    
    def _execute_confirmed_action(self, voice_result, confidence):
        """Execute action after confirmation. Now handles RobotError."""
        action = voice_result.get('action')
        data = voice_result.get('data')
        response_from_llm = voice_result.get('response')
        original_text = voice_result.get('original_text', 'Unknown')

        try:
            try:
                if action == 'full_task' or action == 'write_name':
                    name = data if data else "DEMO"
                    logger.info(f"ACTION: Writing name '{name}'")
                    self.gui.add_action_message(f"Writing '{name}'...")
                    # Confirmación hablada ANTES del movimiento bloqueante
                    self.voice.speak(response_from_llm)
                    self.robot.execute_full_task(name)
                    self.gui.add_action_message(f"Completed writing '{name}'")
                    self.logger.log_command(original_text, voice_result, 'Success', confidence)
                    self.voice.add_to_history(original_text, f"Wrote '{name}' on the ball")

                elif action == 'list_positions':
                    logger.info("ACTION: Listing known positions")
                    self.gui.add_action_message("Retrieving known positions...")
                    self.voice.speak(response_from_llm)
                    positions = self.robot.position_manager.get_all_positions()
                    for pos_name, pos_data in positions.items():
                        pos_info = f"{pos_name}: X={pos_data['x']}, Y={pos_data['y']}, Z={pos_data['z']} - {pos_data['description']}"
                        self.gui.add_action_message(pos_info)
                        logger.info(f"POSITION: {pos_info}")
                    self.logger.log_command(original_text, voice_result, 'Success', confidence)
                
                elif action == 'get_workspace_limits':
                    logger.info("ACTION: Getting workspace limits")
                    self.gui.add_action_message("Retrieving workspace limits...")
                    # Confirmación hablada ANTES de cualquier consulta
                    if response_from_llm:
                        self.voice.speak(response_from_llm)
                    limits_info = self.robot.position_manager.get_workspace_limits_info()
                    self.voice.speak(limits_info)
                    self.logger.log_command(original_text, voice_result, 'Success', confidence)

                elif action == 'save_position':
                    logger.info("ACTION: Saving new position")
                    self.voice.speak(response_from_llm)
                    if isinstance(data, dict):
                        name = data.get('name', 'unnamed')
                        x, y, z = data.get('x'), data.get('y'), data.get('z')
                        if x is None or y is None or z is None:
                            error_msg = "Missing coordinates for position"
                            logger.error(error_msg)
                            self.gui.add_action_message(f"Error: {error_msg}")
                            self.logger.log_command(original_text, voice_result, 'Failed', confidence)
                            return
                        name = self.robot.position_manager.sanitize_position_name(name)
                        if not self.robot.position_manager.is_position_safe(x, y, z):
                            error_msg = f"Position ({x}, {y}, {z}) is outside safe workspace"
                            logger.error(f"SAFETY ERROR: {error_msg}")
                            self.gui.add_action_message(f"Safety error: {error_msg}")
                            self.logger.log_command(original_text, voice_result, 'Failed', confidence)
                            return
                        self.robot.position_manager.add_position(name, x, y, z)
                        self.gui.add_action_message(f"Saved position '{name}' at ({x}, {y}, {z})")
                        self.logger.log_command(original_text, voice_result, 'Success', confidence)

                elif action == 'save_current_position':
                    logger.info("ACTION: Saving current position")
                    name = data if isinstance(data, str) else 'unnamed'
                    name = self.robot.position_manager.sanitize_position_name(name)
                    # Confirmación hablada ANTES de la consulta al robot
                    self.voice.speak(response_from_llm)
                    current_pos = self.robot.get_status()
                    if current_pos:
                        x, y, z = current_pos['x'], current_pos['y'], current_pos['z']
                        if not self.robot.position_manager.is_position_safe(x, y, z):
                            error_msg = f"Current position ({x}, {y}, {z}) is outside safe workspace"
                            logger.error(f"SAFETY ERROR: {error_msg}")
                            self.gui.add_action_message(f"Safety error: {error_msg}")
                            self.logger.log_command(original_text, voice_result, 'Failed', confidence)
                        else:
                            self.robot.position_manager.add_position(name, x, y, z)
                            self.gui.add_action_message(f"Saved current position as '{name}' at ({x}, {y}, {z})")
                            self.logger.log_command(original_text, voice_result, 'Success', confidence)
                    else:
                        error_msg = "Could not get current position (status was None)"
                        logger.error(error_msg)
                        self.gui.add_action_message(f"Error: {error_msg}")
                        self.logger.log_command(original_text, voice_result, 'Failed', confidence)

                elif action == 'delete_position':
                    logger.info("ACTION: Deleting position")
                    self.voice.speak(response_from_llm)
                    name = data if isinstance(data, str) else 'unknown'
                    success = self.robot.position_manager.delete_position(name) # Esta función ya tiene sus propios logs
                    if success:
                        self.gui.add_action_message(f"Deleted position '{name}'")
                        self.logger.log_command(original_text, voice_result, 'Success', confidence)
                    else:
                        self.gui.add_action_message(f"Could not delete position '{name}'")
                        self.logger.log_command(original_text, voice_result, 'Failed', confidence)

                elif action == 'move_sequence':
                    position_list = data if isinstance(data, list) else []
                    logger.info(f"ACTION: Executing move sequence: {position_list}")
                    if not position_list:
                        error_msg = "No sequence provided by AI."
                        logger.error(error_msg)
                        self.gui.add_action_message(f"Error: {error_msg}")
                        self.logger.log_command(original_text, voice_result, 'Failed', confidence)
                        return
                    all_positions_exist = True
                    for pos_name in position_list:
                        if not self.robot.position_manager.position_exists(pos_name):
                            all_positions_exist = False
                            error_msg = f"Position '{pos_name}' not found. Cancelling sequence."
                            logger.error(error_msg)
                            self.gui.add_action_message(error_msg)
                            self.voice.speak(self.language_manager.get_text('sequence_position_not_found', pos_name))
                            self.logger.log_command(original_text, voice_result, 'Failed', confidence)
                            break
                    if not all_positions_exist:
                        return
                    
                    self.voice.speak(response_from_llm)
                    success = self.robot.execute_sequence(position_list)
                    
                    if success:
                        self.gui.add_action_message("Sequence completed.")
                        self.voice.speak(self.language_manager.get_text('sequence_completed'))
                        self.logger.log_command(original_text, voice_result, 'Success', confidence)
                    else:
                        self.gui.add_action_message("Sequence failed during execution.")
                        self.voice.speak(self.language_manager.get_text('sequence_failed'))
                        self.logger.log_command(original_text, voice_result, 'Failed', confidence)

                elif action == 'robot_command':
                    command = data.get('command') if isinstance(data, dict) else data
                    if not command: return
                    logger.info(f"ACTION: Robot command '{command}'")
                    
                    if command == 'save_position':
                        logger.warning("LLM used 'robot_command' for save_position, redirecting...")
                        error_msg = "Cannot save position - please specify a name"
                        self.gui.add_action_message(error_msg)
                        self.logger.log_command(original_text, voice_result, 'Failed', confidence)
                        return
                    if command.startswith('save_'):
                        logger.warning(f"LLM used 'robot_command' with '{command}', redirecting...")
                        pos_name = command.replace('save_', '').replace('position_', '')
                        if pos_name:
                            logger.info(f"REDIRECT: Saving current position as '{pos_name}'")
                            fake_result = { 'action': 'save_current_position', 'data': pos_name, 'response': response_from_llm, 'original_text': original_text }
                            self._execute_confirmed_action(fake_result, confidence)
                            return
                    
                    self.gui.add_action_message(f"Executing command: {command}")
                    
                    if command == 'status':
                        position = self.robot.get_status()
                        if position:
                            response_text = f"Position X: {position['x']}, Y: {position['y']}, Z: {position['z']}"
                            self.voice.speak(response_text)
                            self.gui.add_wally_message(response_text)
                            self.logger.log_command(original_text, voice_result, 'Success', confidence)
                        else:
                            self.voice.speak("I had trouble getting my position.")
                            self.logger.log_command(original_text, voice_result, 'Failed', confidence)
                    else:
                        # Confirmación hablada ANTES del movimiento bloqueante
                        self.voice.speak(response_from_llm)
                        success = self.robot.execute_command(command)
                        if success:
                            self.gui.add_action_message(f"Command '{command}' completed")
                            self.logger.log_command(original_text, voice_result, 'Success', confidence)
                        else:
                            self.voice.speak(f"I had trouble executing the command '{command}'.")
                            self.gui.add_action_message(f"Command '{command}' failed")
                            self.logger.log_command(original_text, voice_result, 'Failed', confidence)
                
                elif action == 'get_joint_status':
                    logger.info("ACTION: Getting joint status")
                    self.gui.add_action_message("Retrieving joint angles...")
                    # Confirmación hablada ANTES de consultar al robot
                    self.voice.speak(response_from_llm)
                    joint_angles = self.robot.get_joint_status()
                    if joint_angles:
                        response_text = (f"My current angles are: "
                                         f"J1: {joint_angles['j1']}°, J2: {joint_angles['j2']}°, "
                                         f"J3: {joint_angles['j3']}°, J4: {joint_angles['j4']}°, "
                                         f"J5: {joint_angles['j5']}°, J6: {joint_angles['j6']}°")
                        self.voice.speak(response_text)
                        self.logger.log_command(original_text, voice_result, 'Success', confidence)
                    else:
                        error_msg = "Could not get joint angles (status was None)"
                        self.voice.speak(error_msg)
                        self.gui.add_action_message(f"Error: {error_msg}")
                        self.logger.log_command(original_text, voice_result, 'Failed', confidence)

                elif action == 'conversation':
                    logger.info("ACTION: Conversation response")
                    self.voice.speak(response_from_llm)
                    self.logger.log_command(original_text, voice_result, 'Success', confidence)
                    self.voice.add_to_history(original_text, response_from_llm)
                
                elif action == 'quit':
                    logger.info("ACTION: Quit command received")
                    self.running = False
                    self.voice.speak(response_from_llm)
                    self.logger.log_command(original_text, voice_result, 'Success', confidence)
                    self.logger.print_statistics()
                    
            except RobotError as e:
                logger.error(f"ROBOT ERROR during action: {e}")
                self.gui.add_action_message(f"Robot Error: {e}")
                self.voice.speak(self.language_manager.get_text('robot_not_connected_command'))
                self.logger.log_command(original_text, voice_result, 'Failed (RobotError)', confidence)
                
        except Exception as e:
            logger.exception("CRITICAL: Unhandled error in _execute_confirmed_action logic")
            self.logger.log_command(original_text, voice_result, 'Failed (Exception)', confidence)
    
    def trigger_listening_session(self):
        """Start listening session in separate thread"""
        if self.is_listening:
            logger.warning("Already listening, trigger ignored")
            return
        
        logger.info("Triggering listening session...")
        listen_thread = threading.Thread(target=self.run_listening_cycle)
        listen_thread.daemon = True
        listen_thread.start()

    def run_listening_cycle(self):
        """Complete listening cycle: record, process, act"""
        self.is_listening = True
        logger.info("LISTEN_CYCLE: Started")
        
        try:
            logger.debug("LISTEN_CYCLE: Setting GUI listening status to True")
            self.gui.set_listening_status(True)
            self.gui.set_button_state(enabled=False)

            logger.debug("LISTEN_CYCLE: Calling voice.listen_and_process()")
            voice_result = self.voice.listen_and_process()
            logger.debug(f"LISTEN_CYCLE: Got result: {voice_result is not None}")

            if voice_result and 'original_text' in voice_result:
                user_text = voice_result['original_text']
                logger.info(f"LISTEN_CYCLE: Transcribed: '{user_text}'")
                self.gui.add_user_message(user_text)
                self.execute_action(voice_result)

        except Exception as e:
            logger.exception("CRITICAL: Error in listening cycle")
        finally:
            logger.info("LISTEN_CYCLE: Entering finally block")
            self.gui.set_listening_status(False)
            self.gui.set_button_state(enabled=True)
            self.is_listening = False
            logger.info("LISTEN_CYCLE: Completed")

    def shutdown(self):
        """Shutdown sequence"""
        logger.info("Starting shutdown sequence...")

        logger.info("\n" + "="*30 + " FINAL SESSION STATISTICS " + "="*30)

        self.logger.print_statistics() 
        logger.info("="*88)

        try:
            self.voice.speak("Goodbye!")
            time.sleep(1)
        except Exception as e:
            logger.warning(f"Could not speak goodbye message: {e}")

        # DETENER HILO TTS ANTES DE CERRAR PYGAME/GUI
        logger.info("Stopping TTS worker...")
        if self.voice:
             self.voice.stop_tts_worker()

        if self.robot and self.robot.is_connected:
            logger.info("Disconnecting robot...")
            self.robot.disconnect()

        # LIMPIEZA DE PYGAME 
        logger.info("Quitting pygame mixer...")


        logger.info("Closing GUI...")
        if self.gui_integrator:
            self.gui_integrator.stop_gui()

        logger.info("System shutdown complete")

def main():
    """Main function"""
    setup_logging()

    wally = None
    try:
        wally = WallyCoordinator()
        if wally.startup_sequence():
            wally.main_loop()

    except Exception as e:
        logger.critical(f"CRITICAL ERROR in main: {e}", exc_info=True)

    finally:
        if wally:
            wally.shutdown()
        else:
            logger.info("Wally coordinator failed to initialize or did not run. Shutting down.")
           
            # Asegurarse de que pygame se cierre incluso si wally no se inicializó
            if pygame.mixer.get_init():
                pygame.mixer.quit()
                logger.info("Pygame mixer quit called in final exception handler.")

if __name__ == "__main__":
    main()