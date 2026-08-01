#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Visualization Simple - Sistema mínimo de visualización 3D para escritura esférica
Solo muestra la trayectoria de escritura sin dependencias externas complejas
"""

import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import numpy as np
import logging

logger = logging.getLogger(__name__)


def visualize_writing(text, letter_points_dict, writing_config):
    """
    Visualiza la escritura de un texto sobre una superficie plana (vista simplificada).
    
    Args:
        text (str): Texto a visualizar
        letter_points_dict (dict): Diccionario con definiciones de letras (de lettres_1x1.py)
        writing_config (dict): Configuración de escritura (letter_width, letter_height, etc.)
    """
    try:
        logger.info(f"Generating 3D visualization for text: '{text}'")
        
        # Extraer parámetros
        start_x = writing_config.get('start_x', 250)
        start_y = writing_config.get('start_y', 100)
        letter_width = writing_config.get('letter_width', 25)
        letter_height = writing_config.get('letter_height', 20)
        writing_height = writing_config.get('writing_height', 85)
        lift_height = writing_config.get('lift_height', 105)
        
        # Recolectar todos los puntos
        all_points = []
        current_x = start_x
        current_y = start_y
        
        for char in text.upper():
            if char == ' ':
                current_x += letter_width * 1.5
                continue
            
            if char not in letter_points_dict:
                logger.warning(f"Character '{char}' not defined, skipping")
                current_x += letter_width
                continue
            
            # Obtener puntos de la letra
            letter_points = letter_points_dict[char]
            
            for point in letter_points:
                z_control, x_norm, y_norm = point
                
                # Calcular posición real
                real_x = current_x + (x_norm * letter_width)
                real_y = current_y + (y_norm * letter_height)
                real_z = lift_height if z_control == -1 else writing_height
                
                all_points.append([real_x, real_y, real_z])
            
            current_x += letter_width
        
        if not all_points:
            logger.warning("No points to visualize")
            return
        
        # Convertir a numpy array
        points = np.array(all_points)
        
        # Crear figura 3D
        fig = plt.figure(figsize=(12, 8))
        ax = fig.add_subplot(111, projection='3d')
        
        # Separar puntos por altura (escritura vs. movimiento aéreo)
        writing_points = points[points[:, 2] == writing_height]
        lift_points = points[points[:, 2] == lift_height]
        
        # Plotear trayectoria completa
        ax.plot(points[:, 0], points[:, 1], points[:, 2], 
                'b-', linewidth=1, alpha=0.3, label='Trayectoria completa')
        
        # Plotear puntos de escritura
        if len(writing_points) > 0:
            ax.scatter(writing_points[:, 0], writing_points[:, 1], writing_points[:, 2],
                      c='red', s=20, label='Escritura (marcador en contacto)', alpha=0.8)
        
        # Plotear puntos de movimiento aéreo
        if len(lift_points) > 0:
            ax.scatter(lift_points[:, 0], lift_points[:, 1], lift_points[:, 2],
                      c='green', s=10, label='Movimiento aéreo', alpha=0.5)
        
        # Configurar ejes
        ax.set_xlabel('X (mm)', fontsize=10)
        ax.set_ylabel('Y (mm)', fontsize=10)
        ax.set_zlabel('Z (mm)', fontsize=10)
        ax.set_title(f'Visualización de escritura: "{text}"', fontsize=14, fontweight='bold')
        
        # Ajustar límites para mejor visualización
        margin = 20
        ax.set_xlim(points[:, 0].min() - margin, points[:, 0].max() + margin)
        ax.set_ylim(points[:, 1].min() - margin, points[:, 1].max() + margin)
        ax.set_zlim(points[:, 2].min() - margin, points[:, 2].max() + margin)
        
        # Añadir leyenda
        ax.legend(loc='upper right')
        
        # Ajustar ángulo de vista para mejor perspectiva
        ax.view_init(elev=20, azim=45)
        
        # Grid
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        logger.info("Visualization window created successfully")
        plt.show()
        
    except Exception as e:
        logger.error(f"Error during visualization: {e}", exc_info=True)


def visualize_writing_sphere(text, letter_points_dict, writing_config, ball_radius=20):
    """
    Visualiza la escritura proyectada sobre una esfera (versión simplificada).
    
    Args:
        text (str): Texto a visualizar
        letter_points_dict (dict): Diccionario con definiciones de letras
        writing_config (dict): Configuración de escritura
        ball_radius (float): Radio de la esfera (pelota) en mm
    """
    try:
        logger.info(f"Generating spherical 3D visualization for text: '{text}'")
        
        # Parámetros de proyección esférica (simplificados)
        letter_width = writing_config.get('letter_width', 25)
        letter_height = writing_config.get('letter_height', 20)
        
        # Recolectar puntos y proyectar sobre esfera
        sphere_points = []
        
        for i, char in enumerate(text.upper()):
            if char == ' ':
                continue
            
            if char not in letter_points_dict:
                logger.warning(f"Character '{char}' not defined, skipping")
                continue
            
            letter_points = letter_points_dict[char]
            
            # Offset horizontal por letra
            angle_offset = i * (letter_width * 1.2) * (2 * np.pi) / (ball_radius * 2 * np.pi)
            
            for point in letter_points:
                z_control, x_norm, y_norm = point
                
                # Calcular ángulos
                theta = (x_norm - 0.5) * (letter_width * 2 * np.pi / (ball_radius * 2 * np.pi)) + angle_offset
                phi = (y_norm - 0.5) * (letter_height * 2 * np.pi / (ball_radius * 2 * np.pi))
                
                # Radio con offset para simular presión del marcador
                radius = ball_radius + z_control * (-5)  # -5mm cuando z_control=0 (escritura)
                
                # Conversión esférica -> cartesiana
                x = radius * np.cos(phi) * np.sin(theta)
                y = radius * np.sin(phi)
                z = radius * np.cos(phi) * np.cos(theta)
                
                sphere_points.append([x, y, z, z_control])
        
        if not sphere_points:
            logger.warning("No points to visualize")
            return
        
        points = np.array(sphere_points)
        
        # Crear figura 3D
        fig = plt.figure(figsize=(12, 8))
        ax = fig.add_subplot(111, projection='3d')
        
        # Dibujar esfera transparente
        u = np.linspace(0, 2 * np.pi, 50)
        v = np.linspace(0, np.pi, 50)
        x_sphere = ball_radius * np.outer(np.cos(u), np.sin(v))
        y_sphere = ball_radius * np.outer(np.sin(u), np.sin(v))
        z_sphere = ball_radius * np.outer(np.ones(np.size(u)), np.cos(v))
        ax.plot_surface(x_sphere, y_sphere, z_sphere, color='lightblue', alpha=0.2, edgecolor='none')
        
        # Separar puntos por tipo
        writing_mask = points[:, 3] == 0  # z_control == 0 significa escritura
        writing_pts = points[writing_mask][:, :3]
        lift_pts = points[~writing_mask][:, :3]
        
        # Plotear trayectoria
        ax.plot(points[:, 0], points[:, 1], points[:, 2], 
                'b-', linewidth=1.5, alpha=0.4, label='Trayectoria')
        
        # Plotear puntos de escritura
        if len(writing_pts) > 0:
            ax.scatter(writing_pts[:, 0], writing_pts[:, 1], writing_pts[:, 2],
                      c='red', s=30, label='Contacto marcador', alpha=0.8, edgecolors='darkred')
        
        # Plotear movimientos aéreos
        if len(lift_pts) > 0:
            ax.scatter(lift_pts[:, 0], lift_pts[:, 1], lift_pts[:, 2],
                      c='green', s=15, label='Movimiento sin contacto', alpha=0.5)
        
        # Configurar ejes
        ax.set_xlabel('X (mm)', fontsize=10)
        ax.set_ylabel('Y (mm)', fontsize=10)
        ax.set_zlabel('Z (mm)', fontsize=10)
        ax.set_title(f'Escritura sobre esfera (r={ball_radius}mm): "{text}"', 
                    fontsize=14, fontweight='bold')
        
        # Límites iguales en todos los ejes (para no distorsionar la esfera)
        max_range = ball_radius * 1.5
        ax.set_xlim(-max_range, max_range)
        ax.set_ylim(-max_range, max_range)
        ax.set_zlim(-max_range, max_range)
        
        # Aspecto 1:1:1
        ax.set_box_aspect([1, 1, 1])
        
        ax.legend(loc='upper right')
        ax.view_init(elev=15, azim=30)
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        logger.info("Spherical visualization window created successfully")
        plt.show()
        
    except Exception as e:
        logger.error(f"Error during spherical visualization: {e}", exc_info=True)


if __name__ == "__main__":
    # Test básico
    from lettres_1x1 import A_points, B_points
    
    test_letters = {'A': A_points, 'B': B_points}
    test_config = {
        'start_x': 250, 'start_y': 100,
        'letter_width': 25, 'letter_height': 20,
        'writing_height': 85, 'lift_height': 105
    }
    
    print("Testing flat visualization...")
    visualize_writing("AB", test_letters, test_config)
    
    print("\nTesting spherical visualization...")
    visualize_writing_sphere("AB", test_letters, test_config)