def contar_vocales(texto: str) -> int:
    if not isinstance(texto, str):
        raise TypeError("El argumento debe ser una cadena de texto")
    
    vocales = "aeiouAEIOU"
    return sum(1 for letra in texto if letra in vocales)

def es_palindromo(texto: str) -> bool:
    if not texto:
        return False
    
    # Limpiamos espacios y pasamos a minúsculas
    limpio = ''.join(c.lower() for c in texto if c.isalnum())
    return limpio == limpio[::-1]