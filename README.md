# Auto-Test

# Idea base
Crear un sistema capaz de generar pruebas unitarias en base a un archivo con un coverage determinado con ayuda de un LLM para el autogenerado del código

# Herramientas
- Qwen2.5-Coder (A través de Ollama local)
- Docker
- Python


# Flujo
1. Lectura de un archivo .py mediante una interfaz web creada por streamlit via python
2. Recolección de dependencias necesarias para poder ejecutar en script en un archivo requirements.txt junto con pytest
3. Análisis y creación de la prueba unitaria por medio de Qwen
4. Levantamiento del Contenedor con una imagen de Python y uv instalado
5. Ejecución de los tests
6. Verificación del coverage (en caso de que sea menor a lo previsto o genera algún error, vuelve al paso 3 dando como base el .py del test y vuelve a mejorar el test)

# Uso
Antes de ejecutar el script [app.py](./app/app.py) debemos de tener creada la imagen sobre la cual se ejecutarán el loop de pruebas.
´´´bash
docker build -t test-worker -f Dockerfile.worker .
´´´