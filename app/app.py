import streamlit as st
import requests
import os
import uuid
import time
import docker
import re

# 1. Configuración de directorios
WORKSPACE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "workspace"))
os.makedirs(WORKSPACE_DIR, exist_ok=True)

st.set_page_config(page_title="Auto-Test Agent", page_icon="🤖", layout="wide")

try:
    docker_client = docker.from_env()
except Exception as e:
    st.error("No se pudo conectar a Docker. ¿Está Docker Desktop abierto?")
    st.stop()

# 2. Funciones de limpieza y análisis
def limpiar_codigo(respuesta_llm):
    """Extrae solo el código Python si el LLM lo envuelve en markdown."""
    match = re.search(r"```python(.*?)```", respuesta_llm, re.DOTALL)
    if match:
        return match.group(1).strip()
    # Si no hay markdown, asumimos que devolvió solo el código
    return respuesta_llm.strip()

def extraer_coverage(log_texto):
    """Busca la línea 'TOTAL' en el log de pytest y extrae el porcentaje."""
    # Busca algo como: TOTAL  15  2  86%
    match = re.search(r"TOTAL.*?\s+(\d+)%", log_texto)
    if match:
        return int(match.group(1))
    return 0

def extraccion_funciones(codigo_python):
    """Extrae los nombres de las funciones definidas en el código Python."""
    return re.findall(r"def\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\(", codigo_python)

def extraccion_clases(codigo_python):
    """Extrae los nombres de las clases definidas en el código Python."""
    return re.findall(r"class\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*[:\(]", codigo_python)


def extraer_dependencias(codigo_python):
    """Extrae las librerías de terceros de un script de Python."""
    
    # Expresión regular para encontrar todos los imports de primer nivel
    # (ej. import pandas, from numpy import ...).
    imports = re.findall(r"^(?:from|import)\s+([a-zA-Z0-9_]+)", codigo_python, re.MULTILINE)
    
    # Lista de librerías estándar de Python (comunes).
    # Una solución más robusta usaría stdlib-list, pero esto evita dependencias.
    stdlib = {
        "os", "sys", "re", "json", "datetime", "time", "math", "random", 
        "collections", "itertools", "functools", "pathlib", "argparse",
        "logging", "shutil", "subprocess", "typing", "unittest", "uuid"
    }
    
    # Devolver solo las que no son estándar y son únicas
    return sorted(list(set(imp for imp in imports if imp not in stdlib)))

# 3. Función del Agente (LLM)
def llamar_a_qwen(codigo_original, test_actual=None, error_log=None, coverage=None):
    """Se comunica con Qwen2.5-Coder localmente vía Ollama."""
    
    # Reglas estrictas que el LLM nunca debe olvidar
    instrucciones_base = """
    REGLAS CRÍTICAS:
    0. Siempre lee el archivo detalles_codigo.txt para saber qué funciones, clases y dependencias existen en el código original. No asumas nada que no esté ahí.
    1. El código a testear está en un archivo llamado `codigo_original.py`. DEBES importarlo (ej. `from codigo_original import multiply, main`).
    2. Para capturar prints, usa el fixture `capsys` nativo de pytest pasándolo a tu test (ej. `def test_main(capsys, mocker):`).
    3. Para simular inputs, es OBLIGATORIO usar `mocker.patch('builtins.input', side_effect=[...])`. Si no mockeas input, dará OSError.
    4. Devuelve SOLO código Python ejecutable, sin texto en markdown ni explicaciones.
    5. Siempre añade `import pytest` al inicio de tu código devuelto.
    6. Si es posible trata de mantener la metodología AAA (Arrange, Act, Assert) en tus tests para mayor claridad.
    7. Si hay funciones que crees necesarias pero no existen, usar skip para omitirlas, pero en la descripcion del skip explica que función falta y por qué la omitiste. NO inventes funciones que no existen en el código original.
    8. EXACTITUD EN TEXTOS: Si una aserción falla por diferencias de acentos, espacios o faltan prefijos (String diff), COPIA el valor exacto del 'diff:' del log. NO intentes predecir de forma humana ni agregues "Error:" a menos que sea explícito.
    9. NO inventes validaciones ni aserciones de excepciones (como ValueError) si el código original no las lanza explícitamente. Testea SOLO el comportamiento real del código.
    10. IMPORTACIONES CLAVE: NO intentes importar built-ins como `ValueError` o `Exception` desde `codigo_original`. Si necesitas usar librerías estándar como `json` u `os` en tu test, impórtalas globalmente al principio del código (`import json`).
    11. Usa solo las funciones que existen en el código original. Para ello usa la funcion extraccion_funciones(codigo_original) para saber que funciones existen y cuales no. Si necesitas usar una función que no existe, haz un skip con la razón.
    12. Usa solo las clases que existen en el código original, si no existen, ignora esta regla y trabaja solo con las funciones definidas que existan. Para ello usa la funcion extraccion_clases(codigo_original) para saber que clases existen y cuales no. Si necesitas usar una clase que no existe, haz un skip con la razón.
    """
    
    if error_log:
        prompt = f"""
        Las pruebas que escribiste fallaron.
        {instrucciones_base}
        
        Test actual:
        {test_actual}
        
        Error devuelto por Pytest:
        {error_log}
        
        Corrige el test para solucionar el error exacto del log.
        """
    elif coverage is not None:
        prompt = f"""
        El test funciona, pero solo alcanza {coverage}% de cobertura.
        {instrucciones_base}
        
        Test actual:
        {test_actual}
        
        Añade más casos de prueba para alcanzar el 100%.
        """
    else:
        prompt = f"""
        Eres un ingeniero QA experto en Python. Escribe pruebas unitarias para este código.
        {instrucciones_base}
        
        Código original a testear:
        {codigo_original}
        """

    url = "http://localhost:11434/api/generate"
    payload = {
        "model": "qwen2.5-coder",
        "prompt": prompt,
        "stream": False
    }
    
    response = requests.post(url, json=payload)
    respuesta_raw = response.json().get("response", "")
    
    return limpiar_codigo(respuesta_raw)

# 4. Interfaz y Bucle Principal
st.title("🤖 Auto-Test Agent")
col1, col2 = st.columns([1, 2])

with col1:
    st.header("Configuración")
    target_coverage = st.slider("Target de Coverage (%)", 50, 100, 80)
    max_retries = st.number_input("Máximo de reintentos", 1, 5, 3)
    uploaded_file = st.file_uploader("Sube tu archivo .py", type=["py"])

with col2:
    st.header("Terminal del Agente")
    
    if uploaded_file and st.button("Iniciar Auto-Test", type="primary"):
        run_id = str(uuid.uuid4())[:8]
        run_path = os.path.join(WORKSPACE_DIR, run_id)
        os.makedirs(run_path, exist_ok=True)
        
        code_content = uploaded_file.getvalue().decode("utf-8")
        with open(os.path.join(run_path, "codigo_original.py"), "w", encoding="utf-8") as f:
            f.write(code_content)
            
        # Generar un requirements.txt dinámico para el contenedor
        reqs = ["pytest", "pytest-cov", "pytest-mock"]
        
        # Extraer dependencias automáticamente del código subido
        dependencias_detectadas = extraer_dependencias(code_content)
        if dependencias_detectadas:
            reqs.extend(dependencias_detectadas)
            st.info(f"🔍 Dependencias detectadas: `{', '.join(dependencias_detectadas)}`")

        funciones_detectadas = extraccion_funciones(code_content)
        clases_detectadas = extraccion_clases(code_content)
        st.info(f"🔍 Funciones detectadas: `{', '.join(funciones_detectadas)}`")
        st.info(f"🔍 Clases detectadas: `{', '.join(clases_detectadas)}`")
        with open(os.path.join(run_path, "detalles_codigo.txt"), "w", encoding="utf-8") as f:
            f.write(f"Funciones detectadas:\n{', '.join(funciones_detectadas)}\n\n")
            f.write(f"Clases detectadas:\n{', '.join(clases_detectadas)}\n\n")
            f.write(f"Dependencias detectadas:\n{', '.join(dependencias_detectadas)}\n")

        with open(os.path.join(run_path, "requirements.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(reqs) + "\n")
            
        status_box = st.empty()
        logs_box = st.empty()
        
        current_retry = -1
        coverage_reached = 0
        success = False
        
        test_code_actual = None
        error_del_contenedor = None
        
        while current_retry < max_retries and coverage_reached < target_coverage:
            current_retry += 1
            status_box.warning(f"🔄 **Intento {current_retry}/{max_retries}** - Qwen está pensando...")
            
            # Llamar a la IA
            test_code_actual = llamar_a_qwen(
                codigo_original=code_content, 
                test_actual=test_code_actual, 
                error_log=error_del_contenedor, 
                coverage=coverage_reached if current_retry > 1 else None
            )
            
            # Guardar el test generado
            with open(os.path.join(run_path, "test_codigo_original.py"), "w", encoding="utf-8") as f:
                f.write(test_code_actual)

            with st.expander(f"Ver código generado por Qwen (Intento {current_retry})"):
                st.code(test_code_actual, language="python")
            
            status_box.info(f"🐳 **Intento {current_retry}** - Ejecutando tests en Docker...")
            
            try:
                # Ejecutamos instalando los requirements primero y luego pytest
                cmd_docker = "bash -c 'uv pip install --system --quiet -r requirements.txt && python -m pytest --cov=codigo_original --cov-report=term-missing --color=no'"                
                
                container = docker_client.containers.run(
                    image="test-worker",
                    command=cmd_docker,
                    volumes={run_path: {'bind': '/app', 'mode': 'rw'}},
                    detach=True
                )
                
                logs_output = ""
                st.write("📦 **Logs del contenedor en tiempo real:**")
                log_placeholder = st.empty()
                
                for line in container.logs(stream=True):
                    logs_output += line.decode("utf-8")
                    log_placeholder.code(logs_output, language="bash")
                
                result = container.wait()
                container.remove()
                
                if result['StatusCode'] != 0:
                    # Test falló o hubo error de sintaxis
                    error_del_contenedor = logs_output
                    status_box.error(f"❌ Pytest falló (Exit Code: {result['StatusCode']}). Enviando log a Qwen para corrección...")
                    time.sleep(2)
                else:
                    # Test pasó sin errores de compilación, leemos el coverage
                    coverage_reached = extraer_coverage(logs_output)
                    error_del_contenedor = None 
                    
                    if coverage_reached >= target_coverage:
                        success = True
                        break
                    
            except Exception as e:
                status_box.error(f"❌ Error al ejecutar el contenedor Docker: {str(e)}")
                break
        
        if success:
            status_box.success(f"🎉 ¡Éxito! Cobertura final: {coverage_reached}% en {current_retry} intentos.")
            st.balloons()
        else:
            status_box.error(f"⚠️ Se agotaron los reintentos. Cobertura: {coverage_reached}%")