#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Voice Handler - Whisper + LLM + TTS
"""

from faster_whisper import WhisperModel
import sounddevice as sd
import numpy as np
import json
import os
import threading
import queue
from datetime import datetime
from openai import OpenAI
from language_manager import LanguageManager
from gtts import gTTS
from pydub import AudioSegment
from io import BytesIO
import pygame
import traceback
import logging  
import tempfile

logger = logging.getLogger(__name__)

# Configuration
client = OpenAI()

class VoiceError(Exception):
    """Custom exception for critical voice system failures."""
    pass

class VoiceProcessor:
    def __init__(self, gui=None, config=None):
        """Initialize voice processor"""
        logger.info("Loading voice system...")
        self.gui = gui
        self.language_manager = LanguageManager()

        if config:
            self.config = config
        else:
            logger.warning("No voice_config provided, using fallback defaults.")
            self.config = self._get_default_config()

        self.history_file = self.config.get('history_file', 'conversation_history.json')
        self.conversation_history = [] 
        self._load_history() 

        logger.info(f"Loading Whisper model ({self.config['whisper_model']})...")
        self.whisper_model = WhisperModel(
            self.config['whisper_model'],
            device=self.config['whisper_device'],
            compute_type=self.config['whisper_compute']
        )

        self.llm_client = client

        logger.info("Initializing pygame mixer...")
        try:
            pygame.mixer.init()
        except pygame.error as e:
            logger.error(f"Failed to initialize pygame mixer: {e}. Audio playback will not work.")
            
        self.tts_queue = queue.Queue()
        self.tts_stop = False

        logger.info("Starting TTS worker...")

        self.tts_thread = threading.Thread(target=self._tts_worker, daemon=True)
        self.tts_thread.start()

        self.sample_rate = self.config['audio_sample_rate']
        logger.info("Voice system initialized")

    def _get_default_config(self):
        """Get default voice config if none is provided."""
        return {
            "whisper_model": "base", "whisper_device": "cpu", "whisper_compute": "int8",
            "audio_sample_rate": 16000, "audio_duration": 5, "audio_silence_threshold": 0.01,
            "llm_model": "gpt-3.5-turbo", "llm_temperature": 0.4,
            "history_file": "conversation_history.json"
        }
    
    def set_gui(self, gui):
        """Set GUI reference"""
        self.gui = gui
    
    def set_language(self, language_code):
        """Change language"""
        success = self.language_manager.set_language(language_code)
        if success:
            lang_name = self.language_manager.get_language_name(language_code)
            logger.info(f"Language set to: {lang_name}")
            return True
        return False
    
    def get_language(self):
        """Get current language"""
        return self.language_manager.get_language()
    
    def get_supported_languages(self):
        """Get supported languages"""
        return self.language_manager.get_supported_languages()
    
    def get_language_name(self, language_code):
        """Get language name"""
        return self.language_manager.get_language_name(language_code)
    
    def _tts_worker(self):
        """TTS worker thread using Google TTS"""
        logger.info("TTS worker started")

        while not self.tts_stop:
            temp_file = None 
            try:
                text = self.tts_queue.get(timeout=1)
                if text is None:
                    break

                logger.debug(f"TTS: Processing text ({len(text)} chars): '{text[:50]}...'")

                try:
                    lang_map = { 'en': 'en', 'es': 'es', 'fr': 'fr' }
                    lang_code = lang_map.get(self.language_manager.get_language(), 'en')
                    logger.debug(f"TTS: Using language '{lang_code}'")

                    logger.debug("TTS: Generating speech with gTTS...")
                    tts = gTTS(text=text, lang=lang_code, slow=False)

                    # ARCHIVO TEMPORAL ---
                    fd, temp_file_path = tempfile.mkstemp(suffix='.mp3')
                    os.close(fd) 
                    temp_file = temp_file_path 
                    tts.save(temp_file)
                   

                    logger.debug("TTS: Loading audio with pygame...")
                   
                    if pygame.mixer.get_init():
                        pygame.mixer.music.load(temp_file)

                        logger.debug("TTS: Playing audio...")
                        pygame.mixer.music.play()

                        while pygame.mixer.music.get_busy():
                            pygame.time.Clock().tick(10)
                        logger.debug("TTS: Speech playback completed.")
                    
                        pygame.mixer.music.unload()
                        logger.debug("TTS: Unloaded audio file from mixer.")
                    
                    else:
                        logger.warning("TTS: Pygame mixer not initialized. Skipping playback.")

                    logger.debug("TTS: Speech processing completed successfully")

                except Exception as e:
                    logger.exception(f"TTS: ERROR during speech generation/playback for text '{text[:30]}...'")

            except queue.Empty:
                continue
            except Exception as e:
                logger.exception("CRITICAL: Error in TTS worker loop")
            
            # BLOQUE FINALLY PARA ASEGURAR LIMPIEZA 
            finally:
                if temp_file and os.path.exists(temp_file):
                    try:
                        os.remove(temp_file)
                        logger.debug(f"TTS: Removed temp file {temp_file}")
                    except Exception as e:
                        logger.warning(f"TTS: Could not remove temp file {temp_file}: {e}")
                temp_file = None 

        logger.info("TTS worker stopped")

    def speak(self, text):
        """Queue text for speech"""
        logger.info(f"Voice output queued: {text[:50]}...")
        if self.gui:
            self.gui.add_wally_message(text)
        self.tts_queue.put(text)
    
    def record_audio(self, duration=None):
        """Record audio from microphone. Raises VoiceError on failure."""
        if duration is None:
            duration = self.config['audio_duration']
        logger.info(f"Recording audio ({duration} seconds)...")
        if self.gui:
            self.gui.add_system_message(f"Recording {duration} seconds")
        try:
            audio_data = sd.rec(
                int(duration * self.sample_rate),
                samplerate=self.sample_rate,
                channels=1,
                dtype=np.float32
            )
            sd.wait()
            logger.info(f"Recording complete ({len(audio_data)} samples)")
            return audio_data.flatten()
        except Exception as e:
            logger.error(f"Failed to record audio: {e}", exc_info=True)
            if self.gui:
                self.gui.add_system_message(f"Recording error: {e}")
            raise VoiceError(f"Failed to record audio: {e}")
    
    def transcribe_audio(self, audio_data):
        """Transcribe audio with Whisper. Raises VoiceError on failure."""
        try:
            logger.info("Starting Whisper transcription...")
            if self.gui:
                self.gui.add_system_message("Processing audio with Whisper")
            
            if audio_data.max() > 1.0 or audio_data.min() < -1.0:
                audio_data = audio_data / np.max(np.abs(audio_data))
            
            whisper_language = self.language_manager.get_whisper_language_code()
            
            segments, info = self.whisper_model.transcribe(
                audio_data,
                language=whisper_language,
                task='transcribe'
            )
            
            transcribed_text = "".join(segment.text for segment in segments).strip()
            logger.info(f"Transcribed: '{transcribed_text}'")
            return transcribed_text
            
        except Exception as e:
            logger.error(f"Error in Whisper: {e}", exc_info=True)
            if self.gui:
                self.gui.add_system_message(f"Transcription error: {e}")
            raise VoiceError(f"Failed to transcribe audio: {e}")
    
    def process_with_llm(self, text):
        """Process text with LLM. Raises VoiceError on failure."""
        system_prompt = self.language_manager.get_system_prompt()
        try:
            logger.info("Sending to LLM for processing...")
            if self.gui:
                self.gui.add_system_message("Processing with AI")

            conversation_context = self._build_conversation_context()
            messages = [{"role": "system", "content": system_prompt}]
            if conversation_context:
                messages.append({"role": "system", "content": f"Previous conversation context:\n{conversation_context}"})
            messages.append({"role": "user", "content": text})

            response = self.llm_client.chat.completions.create(
                model=self.config['llm_model'],
                messages=messages,
                temperature=self.config['llm_temperature']
            )

            llm_response = response.choices[0].message.content
            logger.debug(f"LLM raw response received ({len(llm_response)} chars)") # Keep raw as debug

            if llm_response.startswith("```json"):
                llm_response = llm_response.replace("```json", "").replace("```", "").strip()

            parsed_response = json.loads(llm_response)

            logger.info(f"LLM Response JSON:\n{json.dumps(parsed_response, indent=2)}")

            return parsed_response

        except Exception as e:
            logger.error(f"Error in LLM: {e}", exc_info=True)
            if self.gui:
                self.gui.add_system_message(f"LLM error: {e}")
            raise VoiceError(f"Failed to process with LLM: {e}")
    
    def _load_history(self):
        """Loads conversation history from the JSON file."""
        if not os.path.exists(self.history_file):
            logger.info(f"History file '{self.history_file}' not found. Starting fresh history.")
            self.conversation_history = []
            return

        try:
            with open(self.history_file, 'r', encoding='utf-8') as f:
                self.conversation_history = json.load(f)

            if not isinstance(self.conversation_history, list):
                logger.warning(f"History file '{self.history_file}' contained invalid data. Resetting history.")
                self.conversation_history = []
            else:
                logger.info(f"Loaded {len(self.conversation_history)} interactions from '{self.history_file}'.")
                # Si el historial cargado es muy largo
                # self.conversation_history = self.conversation_history[-MAX_HISTORY_ON_LOAD:]

        except json.JSONDecodeError:
            logger.error(f"Error decoding JSON from '{self.history_file}'. Starting fresh history.")
            self.conversation_history = []
        except Exception as e:
            logger.error(f"Error loading history from '{self.history_file}': {e}", exc_info=True)
            self.conversation_history = []

    def _save_history(self):
        """Saves the current conversation history to the JSON file."""
        try:
            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump(self.conversation_history, f, indent=2, ensure_ascii=False)
            logger.debug(f"Conversation history saved to '{self.history_file}'.")
        except Exception as e:
            logger.error(f"Error saving history to '{self.history_file}': {e}", exc_info=True)


    def add_to_history(self, user_input, wally_response):
        """Add interaction to conversation history and save."""
        # Safety check (should always exist, but defensive programming)
        if not hasattr(self, 'conversation_history'):
            logger.warning("conversation_history not initialized, creating empty list")
            self.conversation_history = []
        
        self.conversation_history.append({
            'user': user_input,
            'wally_response': wally_response,
            'timestamp': datetime.now().isoformat()
        })

        max_history = self.config.get('max_history_length', 10)
        if len(self.conversation_history) > max_history:
            self.conversation_history = self.conversation_history[-max_history:]

        logger.debug(f"HISTORY: Added interaction (total: {len(self.conversation_history)})")

        self._save_history()

    def _build_conversation_context(self):
        """Build conversation context from history"""
        if not self.conversation_history:
            return ""
        
        context_length = self.config.get('context_length', 5)
        context = "Recent conversation:\n"
        for entry in self.conversation_history[-context_length:]:
            context += f"- User: {entry['user']}\n"
            context += f"  Wally: {entry['wally_response']}\n"
        return context
     
    def listen_and_process(self):
        """Main listening and processing function. Returns dict or None."""
        try:
            logger.info("Starting audio capture...")
            audio_data = self.record_audio(duration=self.config['audio_duration'])
            
            max_amplitude = np.max(np.abs(audio_data))
            logger.debug(f"Audio level: {max_amplitude:.4f}")
            
            if max_amplitude < self.config['audio_silence_threshold']:
                logger.warning("No audio detected (silence)")
                self.speak(self.language_manager.get_text('didnt_hear'))
                return None
            
            transcribed_text = self.transcribe_audio(audio_data)
            
            if not transcribed_text or len(transcribed_text.strip()) < 2:
                logger.warning("Transcription too short or empty")
                self.speak(self.language_manager.get_text('didnt_catch'))
                return None
            
            llm_result = self.process_with_llm(transcribed_text)
            
            logger.info("Voice processing complete")
            return {
                'action': llm_result['action'],
                'data': llm_result.get('data'),
                'original_text': transcribed_text,
                'response': llm_result.get('response')
            }
        
        except VoiceError as e:
            logger.error(f"Error in listen_and_process (VoiceError): {e}")
            if self.gui:
                self.gui.add_system_message(f"Processing error: {e}")
            self.speak(self.language_manager.get_text('glitch_error'))
            return None
        except Exception as e:
            logger.exception("Unexpected error in listen_and_process")
            if self.gui:
                self.gui.add_system_message(f"Processing error: {e}")
            self.speak(self.language_manager.get_text('glitch_error'))
            return None
        
    def stop_tts_worker(self):
        """Signals the TTS worker thread to stop."""
        logger.info("Signaling TTS worker to stop...")
        self.tts_stop = True
        self.tts_queue.put(None) 
        if self.tts_thread.is_alive():
             self.tts_thread.join(timeout=2) 
             if self.tts_thread.is_alive():
                 logger.warning("TTS worker did not stop gracefully.")
