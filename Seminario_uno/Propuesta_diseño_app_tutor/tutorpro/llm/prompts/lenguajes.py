"""Piezas de texto que cambian según el lenguaje elegido por el estudiante.

Se insertan en las plantillas de tareas.txt ({regla}, {estructura}, {escribir}, {nombre}…).
"""

LENGUAJES = {
    "natural": {
        "nombre": "lenguaje natural y pseudocódigo",
        "regla": "Usa SOLO pasos en lenguaje natural y pseudocódigo en español (en bloques de código marcados como pseudocodigo). PROHIBIDO mostrar Python.",
        "estructura": "🧩 Estructura en pseudocódigo",
        "escribir": "🧩 3. Pseudocódigo (explica qué paso del plan se convirtió en cada instrucción)",
        "entregar": "los pasos en lenguaje natural y el pseudocódigo",
        "reglas_ejercicio": "entrada_ejemplo: los datos de ejemplo en una línea. salida_esperada: el resultado esperado para esos datos. solucion_referencia: el algoritmo completo en pseudocódigo en español (Inicio … Fin).",
    },
    "python": {
        "nombre": "Python",
        "regla": "Usa SOLO Python (en bloques de código marcados como python, con comentarios en español). PROHIBIDO mostrar pseudocódigo.",
        "estructura": "🐍 Estructura en Python",
        "escribir": "🐍 3. Código en Python (comentado; explica qué paso del plan se convirtió en cada línea)",
        "entregar": "el programa en Python",
        "reglas_ejercicio": "entrada_ejemplo: el texto EXACTO que se escribe por teclado, un valor por línea (uno por cada input()). salida_esperada: el texto EXACTO que imprime el programa. solucion_referencia: un programa completo en Python que lee con input() y escribe con print() y que, con entrada_ejemplo, produce exactamente salida_esperada.",
    },
}


def nombre_lenguaje(lenguaje: str) -> str:
    return LENGUAJES[lenguaje]["nombre"]
