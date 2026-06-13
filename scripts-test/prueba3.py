import json
import os
from datetime import datetime

def guardar_reporte(datos: dict, ruta_archivo: str) -> str:
    """Guarda un diccionario en un archivo JSON agregando la fecha actual."""
    if not datos:
        raise ValueError("No hay datos para guardar en el reporte")
    
    datos_completos = {
        "fecha_generacion": datetime.now().isoformat(),
        "metadata": datos
    }
    
    try:
        with open(ruta_archivo, 'w', encoding='utf-8') as f:
            json.dump(datos_completos, f, indent=4)
        return f"Éxito: Reporte guardado en {ruta_archivo}"
    except IOError as e:
        return f"Error crítico al escribir el archivo: {str(e)}"

def procesar_metricas(ruta_archivo: str) -> list:
    """Lee un JSON y devuelve las claves en mayúsculas si su valor es mayor a 10."""
    if not os.path.exists(ruta_archivo):
        raise FileNotFoundError(f"No se encontró el reporte en: {ruta_archivo}")
        
    with open(ruta_archivo, 'r', encoding='utf-8') as f:
        contenido = json.load(f)
        
    metricas = contenido.get("metadata", {})
    
    # Filtramos y transformamos los datos
    resultados_destacados = [
        clave.upper() 
        for clave, valor in metricas.items() 
        if isinstance(valor, (int, float)) and valor > 10
    ]
    
    return resultados_destacados