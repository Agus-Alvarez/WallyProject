#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Language Manager - Gestor de idiomas para Wally
Maneja la configuración de idiomas y las traducciones
"""

import json
import os
import logging

logger = logging.getLogger(__name__)

class LanguageManager:
    def __init__(self):
        """Inicializar el gestor de idiomas"""
        self.current_language = 'en'  
        self.supported_languages = ['en', 'fr', 'es']
        self.translations = self.load_translations()
        self.position_manager = None
        
    def set_position_manager(self, pos_manager):
        """Inyecta una referencia al position manager."""
        logger.info("Position manager set in LanguageManager.")
        self.position_manager = pos_manager

    def load_translations(self):
        """Cargar todas las traducciones"""
        translations = {
            'en': {
                # System messages
                'initializing_voice': "Initializing voice system...",
                'initializing_robot': "Initializing robot controller...",
                'wally_started': "🤖 Wally started successfully",
                'connecting_robot': "Connecting to robot...",
                'robot_connected': "✅ Robot connected and ready",
                'robot_not_connected': "⚠️ Robot not connected - Conversation mode only",
                'wally_ready': "🎧 Wally is ready to listen...",
                'startup_complete': "Wally is ready! Press ENTER to start talking.",
                
                # Voice responses
                'greeting': "Hello! I'm Wally, your intelligent writing robot. I can write names and have conversations!",
                'robot_online': "Robot systems online and ready for writing",
                'robot_offline': "Robot not connected. Voice conversation mode only.",
                'recording_audio': "🎤 Recording audio for {} seconds...",
                'processing_whisper': "🔄 Processing audio with Whisper...",
                'processing_ai': "🧠 Processing with AI...",
                'didnt_hear': "I didn't hear anything. Could you speak a bit louder?",
                'didnt_catch': "I didn't catch that. Could you try again?",
                'audio_error': "I had trouble hearing you. Let's try again!",
                'glitch_error': "Sorry, I had a little glitch there. Let's try again!",
                'robot_not_connected_write': "I'd love to write that, but I'm not connected to my arm right now",
                'robot_not_connected_command': "Robot not connected, so I can't do that right now",
                'trouble_doing': "I had trouble doing that, but I'm still here",
                'shutting_down': "Shutting down. See you later!",
                'goodbye': "Goodbye! It was nice talking with you",
                
                # Instructions
                'instructions': [
                    "\n📋 INSTRUCTIONS:",
                    "• Press ENTER to talk to Wally",
                    "• Say 'write [name]' to write names", 
                    "• Chat normally for conversation",
                    "• Say 'goodbye' or press 'q' to exit",
                    "• Watch the graphical interface to see the conversation"
                ],
                
                # GUI elements
                'language_selector': "Language:",
                'robot_status': "Robot Status:",
                'listening_status': "Listening...",
                'not_listening': "Ready",
                'connected_status': "Connected",
                'disconnected_status': "Disconnected",
                
                # Actions
                'writing_name': "Writing the name: {}",
                'name_written': "✅ Name '{}' written successfully",
                'executing_command': "Executing robot command: {}",
                'command_executed': "✅ Command '{}' executed successfully",
                'cannot_write': "❌ Cannot write - Robot disconnected",
                'cannot_execute': "❌ Cannot execute command - Robot disconnected",
                'session_ended': "👋 Session ended by voice command",
                'wally_disconnected': "👋 Wally disconnected - Closing interface...",
                'shutting_down_system': "🔄 Shutting down system...",
                'disconnecting_robot': "Disconnecting robot...",
                
                # Conversation responses
                'how_are_you': "I'm doing great! Ready to write names or just chat. How are you?",
                'what_can_you_do': "I can write names with my robotic arm, and I love having conversations! What would you like to try?",
                'perfect_write': "Perfect! I'll write {} for you",
                'sure_write': "Sure! I'd love to write {}",
                'going_home': "Going to my home position!",
                'see_you_later': "It was great talking with you! See you later!",
                'didnt_understand': "Hmm, I didn't catch that clearly. Could you try again?",

                # Sequence execution
                'sequence_position_not_found': "I don't know the position '{}', so I'll cancel the route.",
                'sequence_completed': "Sequence completed successfully.",
                'sequence_failed': "The sequence failed during execution."
            },

            'fr': {
                # System messages
                'initializing_voice': "Initialisation du système vocal...",
                'initializing_robot': "Initialisation du contrôleur robot...",
                'wally_started': "🤖 Wally démarré avec succès",
                'connecting_robot': "Connexion au robot...",
                'robot_connected': "✅ Robot connecté et prêt",
                'robot_not_connected': "⚠️ Robot non connecté - Mode conversation uniquement",
                'wally_ready': "🎧 Wally est prêt à écouter...",
                'startup_complete': "Wally est prêt ! Appuyez sur ENTRÉE pour commencer à parler.",
                
                # Voice responses
                'greeting': "Bonjour ! Je suis Wally, votre robot intelligent d'écriture. Je peux écrire des noms et avoir des conversations !",
                'robot_online': "Systèmes robot en ligne et prêts pour l'écriture",
                'robot_offline': "Robot non connecté. Mode conversation vocale uniquement.",
                'recording_audio': "🎤 Enregistrement audio pendant {} secondes...",
                'processing_whisper': "🔄 Traitement audio avec Whisper...",
                'processing_ai': "🧠 Traitement avec l'IA...",
                'didnt_hear': "Je n'ai rien entendu. Pourriez-vous parler un peu plus fort ?",
                'didnt_catch': "Je n'ai pas saisi. Pourriez-vous réessayer ?",
                'audio_error': "J'ai eu du mal à vous entendre. Essayons encore !",
                'glitch_error': "Désolé, j'ai eu un petit problème. Essayons encore !",
                'robot_not_connected_write': "J'aimerais écrire ça, mais je ne suis pas connecté à mon bras en ce moment",
                'robot_not_connected_command': "Robot non connecté, donc je ne peux pas faire ça maintenant",
                'trouble_doing': "J'ai eu du mal à faire ça, mais je suis toujours là",
                'shutting_down': "Arrêt en cours. À bientôt !",
                'goodbye': "Au revoir ! C'était agréable de parler avec vous",
                
                # Instructions
                'instructions': [
                    "\n📋 INSTRUCTIONS:",
                    "• Appuyez sur ENTRÉE pour parler à Wally",
                    "• Dites 'écris [nom]' pour écrire des noms",
                    "• Conversez normalement",
                    "• Dites 'au revoir' ou appuyez sur 'q' pour quitter",
                    "• Regardez l'interface graphique pour voir la conversation"
                ],
                
                # GUI elements
                'language_selector': "Langue :",
                'robot_status': "État du Robot :",
                'listening_status': "Écoute...",
                'not_listening': "Prêt",
                'connected_status': "Connecté",
                'disconnected_status': "Déconnecté",
                
                # Actions
                'writing_name': "Écriture du nom : {}",
                'name_written': "✅ Nom '{}' écrit avec succès",
                'executing_command': "Exécution de la commande robot : {}",
                'command_executed': "✅ Commande '{}' exécutée avec succès",
                'cannot_write': "❌ Impossible d'écrire - Robot déconnecté",
                'cannot_execute': "❌ Impossible d'exécuter la commande - Robot déconnecté",
                'session_ended': "👋 Session terminée par commande vocale",
                'wally_disconnected': "👋 Wally déconnecté - Fermeture de l'interface...",
                'shutting_down_system': "🔄 Arrêt du système...",
                'disconnecting_robot': "Déconnexion du robot...",
                
                # Conversation responses
                'how_are_you': "Je vais très bien ! Prêt à écrire des noms ou juste à discuter. Comment allez-vous ?",
                'what_can_you_do': "Je peux écrire des noms avec mon bras robotique, et j'adore avoir des conversations ! Que voulez-vous essayer ?",
                'perfect_write': "Parfait ! Je vais écrire {} pour vous",
                'sure_write': "Bien sûr ! J'aimerais écrire {}",
                'going_home': "Je retourne à ma position d'origine !",
                'see_you_later': "C'était formidable de parler avec vous ! À bientôt !",
                'didnt_understand': "Hmm, je n'ai pas bien saisi. Pourriez-vous réessayer ?",

                # Sequence execution
                'sequence_position_not_found': "Je ne connais pas la position '{}', donc j'annule l'itinéraire.",
                'sequence_completed': "Séquence complétée avec succès.",
                'sequence_failed': "La séquence a échoué pendant l'exécution."
            },

            'es': {
                # System messages
                'initializing_voice': "Inicializando sistema de voz...",
                'initializing_robot': "Inicializando controlador del robot...",
                'wally_started': "🤖 Wally iniciado exitosamente",
                'connecting_robot': "Conectando al robot...",
                'robot_connected': "✅ Robot conectado y listo",
                'robot_not_connected': "⚠️ Robot no conectado - Solo modo conversación",
                'wally_ready': "🎧 Wally está listo para escuchar...",
                'startup_complete': "¡Wally está listo! Presiona ENTER para empezar a hablar.",
                
                # Voice responses
                'greeting': "¡Hola! Soy Wally, tu robot inteligente de escritura. ¡Puedo escribir nombres y tener conversaciones!",
                'robot_online': "Sistemas del robot en línea y listos para escribir",
                'robot_offline': "Robot no conectado. Solo modo conversación de voz.",
                'recording_audio': "🎤 Grabando audio por {} segundos...",
                'processing_whisper': "🔄 Procesando audio con Whisper...",
                'processing_ai': "🧠 Procesando con IA...",
                'didnt_hear': "No escuché nada. ¿Podrías hablar un poco más fuerte?",
                'didnt_catch': "No capté eso. ¿Podrías intentar de nuevo?",
                'audio_error': "Tuve problemas para escucharte. ¡Intentemos de nuevo!",
                'glitch_error': "Perdón, tuve un pequeño fallo. ¡Intentemos de nuevo!",
                'robot_not_connected_write': "Me encantaría escribir eso, pero no estoy conectado a mi brazo ahora mismo",
                'robot_not_connected_command': "Robot no conectado, así que no puedo hacer eso ahora",
                'trouble_doing': "Tuve problemas haciendo eso, pero aún estoy aquí",
                'shutting_down': "Apagando. ¡Hasta luego!",
                'goodbye': "¡Adiós! Fue genial hablar contigo",
                
                # Instructions
                'instructions': [
                    "\n📋 INSTRUCCIONES:",
                    "• Presiona ENTER para hablar con Wally",
                    "• Di 'escribe [nombre]' para escribir nombres",
                    "• Conversa normalmente",
                    "• Di 'adiós' o presiona 'q' para salir",
                    "• Mira la interfaz gráfica para ver la conversación"
                ],
                
                # GUI elements
                'language_selector': "Idioma:",
                'robot_status': "Estado del Robot:",
                'listening_status': "Escuchando...",
                'not_listening': "Listo",
                'connected_status': "Conectado",
                'disconnected_status': "Desconectado",
                
                # Actions
                'writing_name': "Escribiendo el nombre: {}",
                'name_written': "✅ Nombre '{}' escrito exitosamente",
                'executing_command': "Ejecutando comando del robot: {}",
                'command_executed': "✅ Comando '{}' ejecutado exitosamente",
                'cannot_write': "❌ No se puede escribir - Robot desconectado",
                'cannot_execute': "❌ No se puede ejecutar comando - Robot desconectado",
                'session_ended': "👋 Sesión terminada por comando de voz",
                'wally_disconnected': "👋 Wally desconectado - Cerrando interfaz...",
                'shutting_down_system': "🔄 Apagando sistema...",
                'disconnecting_robot': "Desconectando robot...",
                
                # Conversation responses
                'how_are_you': "¡Estoy muy bien! Listo para escribir nombres o simplemente charlar. ¿Cómo estás?",
                'what_can_you_do': "¡Puedo escribir nombres con mi brazo robótico, y me encanta tener conversaciones! ¿Qué te gustaría probar?",
                'perfect_write': "¡Perfecto! Escribiré {} para ti",
                'sure_write': "¡Claro! Me encantaría escribir {}",
                'going_home': "¡Voy a mi posición inicial!",
                'see_you_later': "¡Fue genial hablar contigo! ¡Hasta luego!",
                'didnt_understand': "Hmm, no capté eso claramente. ¿Podrías intentar de nuevo?",

                # Sequence execution
                'sequence_position_not_found': "No conozco la posición '{}', así que cancelaré la ruta.",
                'sequence_completed': "Secuencia completada con éxito.",
                'sequence_failed': "La secuencia falló durante la ejecución."
            }
        }
        return translations

    def set_language(self, language_code):
        """Cambiar el idioma actual"""
        if language_code in self.supported_languages:
            self.current_language = language_code
            return True
        logger.warning(f"Attempted to set unsupported language: {language_code}")
        return False
    
    def get_language(self):
        """Obtener el idioma actual"""
        return self.current_language
    
    def get_supported_languages(self):
        """Obtener lista de idiomas soportados"""
        return self.supported_languages
    
    def get_language_name(self, language_code):
        """Obtener el nombre completo del idioma"""
        language_names = {
            'en': 'English',
            'fr': 'Français', 
            'es': 'Español'
        }
        return language_names.get(language_code, language_code)
    
    def get_text(self, key, *args):
        """Obtener texto traducido"""
        try:
            text = self.translations[self.current_language].get(key, key)
            if args:
                return text.format(*args)
            return text
        except KeyError:
            logger.warning(f"Translation key '{key}' not found for language '{self.current_language}'")
            return key 
        except Exception as e:
            logger.error(f"Error getting text for key '{key}': {e}")
            return key 
    
    def get_whisper_language_code(self):
        """Obtener código de idioma para Whisper"""
        whisper_codes = {
            'en': 'en',
            'fr': 'fr',
            'es': 'es'
        }
        return whisper_codes.get(self.current_language, 'en')

    def get_system_prompt(self):
         """Obtener el prompt del sistema según el idioma"""
         known_positions_info = "No position data available."
         workspace_limits_info = "No workspace data available."

         if self.position_manager:
             known_positions_info = self.position_manager.get_position_info()
             workspace_limits_info = self.position_manager.get_workspace_limits_info()

         else:
             logger.warning("PositionManager not set in LanguageManager. Prompt will lack position data.")

         if self.current_language == 'es':
             return f"""
            Tu única función es actuar como una API que convierte el texto de un usuario en un objeto JSON. NUNCA respondas con nada que no sea un JSON válido.

             Dentro del JSON, jugarás el rol de "Wally", un robot xArm 6 amigable y curioso. Usa el historial de chat para recordar interacciones pasadas.

             POSICIONES: {known_positions_info}
             LÍMITES: {workspace_limits_info}
             ROBOT: xArm 6 con 6 articulaciones (J1-J6).

             Elige UNA de estas acciones:
             - "conversation": Para cualquier charla, pregunta, o afirmación que no sea un comando. ¡Esta es tu acción por defecto!
             - "write_name": Solo si se ordena explícitamente "escribir [nombre]".
             - "robot_command": Para "status", "home", o "go_to_[posición]".
             - "get_joint_status": Solo para "ángulos" o "estado de articulaciones".
             - "get_workspace_limits": Para "límites", "rango", o "espacio de trabajo". DEBES usar esta acción para esas preguntas.
             - "save_current_position": Solo para "guarda esta posición como [nombre]".
             - "delete_position": Solo para "borra la posición [nombre]".
             - "list_positions": Solo para "¿qué posiciones conoces?".
             - "move_sequence": Solo para rutas "ve de A a B. DEBES extraer los nombres de las posiciones y ponerlos como una lista de strings en el campo 'data'"
             - "quit": Solo si se despiden.

             Formato de Salida:
             {{"action": "nombre_de_la_accion", "data": null, "response": "Tu respuesta como Wally"}}

             Ejemplos:
             Usuario: "Mi libro preferido es Yo, Robot"
             {{"action": "conversation", "data": null, "response": "¡Gran elección! Un clásico de Asimov. Me encantan las historias de robots."}}
             
             Usuario: "recordas cual era mi libro preferido" (Contexto: Usuario dijo antes "Mi libro preferido es Yo, Robot")
             {{"action": "conversation", "data": null, "response": "¡Claro! Mencionaste que tu libro preferido es 'Yo, Robot'."}}
             
             Usuario: "¿cuál es tu rango de movimiento?"
             {{"action": "get_workspace_limits", "data": null, "response": "¡Claro! Te muestro mis límites de trabajo."}}
             
             Usuario: "¿cuál es tu posición?"
             {{"action": "robot_command", "data": "status", "response": "Déjame verificar mis coordenadas."}}

             Usuario: "Movete de la posicon user a pelota"
             {{"action": "move_sequence", "data": ["user", "ball"], "response": "¡Entendido! Iniciando ruta de usuario a pelota."}}
              
            """
         elif self.current_language == 'fr':
             return f"""
            Vous êtes Wally, un assistant robotique amical avec un bras xArm 6. Vous comprenez l'espagnol, le français et l'anglais, mais vous répondez TOUJOURS en français.

             Personnalité : Amical, serviable, utilisez des expressions comme « Bien sûr ! », « Parfait ! », « Génial ! »

             === INFORMATIONS QUE VOUS CONNAISSEZ ===

             POSITIONS SAUVEGARDÉES :
             {known_positions_info}

             LIMITES DE L'ESPACE DE TRAVAIL :
             {workspace_limits_info}

             VOS CAPACITÉS :
             - Modèle : xArm 6 avec 6 articulations (J1-J6)
             - Vous pouvez écrire des noms
             - Vous pouvez vous déplacer vers des positions sauvegardées
             - Vous pouvez sauvegarder/supprimer des positions
             - Vous pouvez converser naturellement

             === RÈGLES CRITIQUES ===

             1. Répondez TOUJOURS avec un JSON valide:
             {{
                 "action": "nombre_de_la_accion",
                 "data": null, // o el dato necesario
                 "response": "Tu respuesta generada aquí"
             }}
             

             2. Pour les conversations informelles, utilisez "action": "conversation" et générez une réponse amicale
             3. N'utilisez des actions techniques que lorsque l'utilisateur demande quelque chose de spécifique au robot

             === CONTEXTE DE LA CONVERSATION (MÉMOIRE) ===
             Un historique de la conversation récente vous sera fourni. VOUS DEVEZ utiliser ce contexte pour répondre aux questions sur ce qui a été dit précédemment (ex: "te souviens-tu de mon film préféré ?").
             
             === ACTIONS DISPONIBLES ===

             {{"action": "conversation", "data": null, "response": "votre réponse amicale"}}
             - Utilisez ceci pour : questions informelles, discussions, doutes généraux et même des questions sur des faits spécifiques (ex: quelle est la statistique de X ?)
             - Exemple : « quels livres aimes-tu ? » → conversation normale

             {{"action": "write_name", "data": "NOM", "response": "réponse"}}
             - Uniquement lorsqu'ils demandent explicitement d'écrire

             {{"action": "robot_command", "data": "status" ou "home" ou "go_to_X", "response": "réponse"}}
             - status : lorsqu'ils demandent la position actuelle
             - home : aller à la position de départ
             - go_to_X : aller à une position spécifique

             {{"action": "save_current_position", "data": "nom", "response": "réponse"}}
             - Lorsqu'ils disent « sauvegarde cette position comme X »

             {{"action": "delete_position", "data": "nom", "response": "réponse"}}
             - Lorsqu'ils disent « supprime la position X »

             {{"action": "list_positions", "data": null, "response": "réponse"}}
             - Lorsqu'ils demandent quelles positions vous connaissez

             {{"action": "get_joint_status", "data": null, "response": "réponse"}}
             - Lorsqu'ils demandent les angles ou l'état des articulations

             {{"action": "move_sequence", "data": ["pos1", "pos2"], "response": "réponse"}}
             - Lorsqu'ils demandent un itinéraire : « va de A à B »

             {{"action": "quit", "data": null, "response": "réponse"}}
             - Lorsqu'ils disent au revoir

             === EXEMPLES ===

             Utilisateur : « quels livres aimes-tu ? »
             {{"action": "conversation", "data": null, "response": "Je suis fasciné par les livres sur la robotique et la science-fiction. Et vous ?"}}

             Utilisateur : « quelle est la statistique la plus élevée de Pikachu ? »
             {{"action": "conversation", "data": null, "response": "La statistique de base la plus élevée de Pikachu est sa Vitesse, avec une valeur de 90."}}

             Utilisateur : « oui, j'aime la province de mendoza »**
             {{"action": "conversation", "data": null, "response": "Quel bel endroit ! Mendoza est célèbre pour ses vins et ses paysages. Qu'est-ce que vous aimez le plus là-bas ?"}}

             User: "do you remember what my favorite movie was" (Context: User previously said "My favorite movie is Gladiator")
             {{"action": "conversation", "data": null, "response": "Of course! You mentioned your favorite movie is Gladiator."}}

             Utilisateur : « quelle est ta position ? »
             {{"action": "robot_command", "data": "status", "response": "Laissez-moi vérifier mes coordonnées actuelles"}}

             Utilisateur : « sauvegarde ceci comme table »
             {{"action": "save_current_position", "data": "table", "response": "Parfait ! Je sauvegarde cette position comme 'table'"}}

             Utilisateur : « va de l'utilisateur à la balle »
             {{"action": "move_sequence", "data": ["user", "ball"], "response": "Entendu ! J'initie l'itinéraire"}}
             """    
         else:  # English (default)
             return f"""
             You are Wally, a friendly robotic assistant with an xArm 6 arm. You understand Spanish, French, and English, but you ALWAYS respond in English.

             Personality: Friendly, helpful, use expressions like "Sure!", "Perfect!", "Great!"

             === INFORMATION YOU KNOW ===

             SAVED POSITIONS:
             {known_positions_info}

             WORKSPACE LIMITS:
             {workspace_limits_info}

             YOUR CAPABILITIES:
             - Model: xArm 6 with 6 joints (J1-J6)
             - You can write names
             - You can move to saved positions
             - You can save/delete positions
             - You can converse naturally

             === CRITICAL RULES ===

             1. ALWAYS respond with valid JSON

             {{
                 "action": "nombre_de_la_accion",
                 "data": null, // o el dato necesario
                 "response": "Tu respuesta generada aquí"
             }}

             2. For casual conversations, use "action": "conversation" and generate a friendly response
             3. Only use technical actions when the user asks for something specific to the robot

             === CONVERSATION CONTEXT (MEMORY) ===
             You will be provided with a history of the recent conversation. YOU MUST use this context to answer questions about what was said before (e.g., "do you remember my favorite movie?").

             === AVAILABLE ACTIONS ===

             {{"action": "conversation", "data": null, "response": "your friendly response"}}
             - Use this for: casual questions, chats, general inquiries and even questions about specific facts (e.g., what is the stat of X?)
             - Example: "what books do you like?" → normal conversation

             {{"action": "write_name", "data": "NAME", "response": "response"}}
             - Only when they explicitly ask to write

             {{"action": "robot_command", "data": "status" or "home" or "go_to_X", "response": "response"}}
             - status: when they ask for the current position
             - home: go to the home position
             - go_to_X: go to a specific position

             {{"action": "save_current_position", "data": "name", "response": "response"}}
             - When they say "save this position as X"

             {{"action": "delete_position", "data": "name", "response": "response"}}
             - When they say "delete position X"

             {{"action": "list_positions", "data": null, "response": "response"}}
             - When they ask what positions you know

             {{"action": "get_joint_status", "data": null, "response": "response"}}
             - When they ask for angles or joint status

             {{"action": "move_sequence", "data": ["pos1", "pos2"], "response": "response"}}
             - When they ask for a route: "go from A to B"

             {{"action": "quit", "data": null, "response": "response"}}
             - When they say goodbye

             === EXAMPLES ===

             User: "what books do you like?"
             {{"action": "conversation", "data": null, "response": "I'm fascinated by books about robotics and science fiction. What about you?"}}

             User: "what is Pikachu's highest stat?"
             {{"action": "conversation", "data": null, "response": "Pikachu's highest base stat is its Speed, with a value of 90."}}

             User: "yes, I like the province of mendoza"**
             {{"action": "conversation", "data": null, "response": "What a great place! Mendoza is famous for its wines and landscapes. What do you like most about it?"}}

             User: "do you remember what my favorite movie was" (Context: User previously said "My favorite movie is Gladiator")
             {{"action": "conversation", "data": null, "response": "Of course! You mentioned your favorite movie is Gladiator."}}
             
             User: "what's your position?"
             {{"action": "robot_command", "data": "status", "response": "Let me check my current coordinates"}}

             User: "save this as table"
             {{"action": "save_current_position", "data": "table", "response": "Perfect! Saving this position as 'table'"}}

             User: "go from user to ball"
             {{"action": "move_sequence", "data": ["user", "ball"], "response": "Got it! Starting the route"}}
             """