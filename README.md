# Auto-Test

# Idea base
Crear un sistema capaz de generar pruebas unitarias en base a un archivo con un coverage determinado con ayuda de un LLM para el autogenerado del código

# Herramientas
- Hermes (LLM)
- Docker
- Python


# Flujo
1- Lectura de un archivo .py mediante una interfaz web creada por streamlit via python
2- Recolección de dependencias necesarias para poder ejecutar en script en un archivo requirements.txt junto con pytest
3- Analisis y creacion de la prueba unitaria por medio de Hermes
4- Levantamiento del Contenedor con una distribución de Ubuntu y con Python instalando las dependencias necesarias
5- Ejecución de los tests
6- Verificación del coverage (en caso de que sea menor a lo previsto o genera algún error, vuelve al paso 3 dando como base el .py del test y vuelve a mejorar el test)
