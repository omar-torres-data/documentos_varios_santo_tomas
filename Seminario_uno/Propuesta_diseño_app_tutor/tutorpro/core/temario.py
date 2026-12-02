"""Modelo del dominio: temario, niveles y experiencia previa."""

TEMARIO = {
    "🧠 1. Pensar como programador": [
        "Qué es un algoritmo",
        "Entrada, proceso y salida",
        "Del lenguaje natural al pseudocódigo",
    ],
    "📦 2. Datos y variables": [
        "Variables",
        "Tipos de datos (número, texto, lógico)",
        "Asignación",
        "Leer y escribir datos",
    ],
    "➕ 3. Operaciones": [
        "Operaciones aritméticas",
        "Operaciones de comparación",
        "Operaciones lógicas (y, o, no)",
    ],
    "🔀 4. Decisiones": [
        "Si-Entonces",
        "Si-Entonces-Sino",
        "Decisiones anidadas",
        "Según (casos)",
    ],
    "🔁 5. Repeticiones": [
        "Mientras (condición) Hacer",
        "Repetir-Hasta",
        "Para (contador)",
        "Contadores y acumuladores",
    ],
    "🧰 6. Funciones": [
        "Definir y llamar funciones",
        "Parámetros y retorno",
        "Dividir un problema en partes",
    ],
    "🗂️ 7. Colecciones de datos": [
        "Listas",
        "Recorrer listas",
        "Diccionarios",
    ],
    "📄 8. Archivos": [
        "Leer y escribir archivos de texto",
        "Leer y escribir archivos CSV",
    ],
    "📈 9. Puente al análisis de datos": [
        "Qué es pandas",
        "Cargar un CSV con pandas",
        "Filtrar, agrupar y resumir datos",
    ],
}

# Etiqueta visible -> descripción breve que recibe el modelo
NIVELES = {
    "🟢 Básico": "básico (aplicar la instrucción directamente)",
    "🟡 Intermedio": "intermedio (combinar con temas anteriores)",
    "🔴 Reto": "reto (problema abierto que requiere planear)",
}

EXPERIENCIAS = ["🟢 Nunca he programado", "🟡 Un poco", "🔴 Algo de experiencia"]

# Actividades (una tab por actividad)
ACTIVIDADES = {
    "explicar": "💡 Aprender el tema",
    "clase": "🧑‍🏫 El profesor resuelve",
    "reto": "🎯 Practicar",
    "progreso": "📊 Mi progreso",
    "configuracion": "⚙️ Configuración",   # no es una actividad: elige el modelo (nube o local)
}

# Lenguaje de trabajo que elige el estudiante (todo el contenido se genera en ese lenguaje)
LENGUAJES = {
    "🗣️ Lenguaje natural y pseudocódigo": "natural",
    "🐍 Python": "python",
}
