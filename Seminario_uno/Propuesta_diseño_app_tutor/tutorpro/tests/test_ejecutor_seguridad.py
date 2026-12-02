"""Pruebas del ejecutor de código y del filtro de fuga de soluciones."""

from core.ejecutor import coincide_salida, ejecutar_python
from core.seguridad import contiene_solucion

SOLUCION = """nota1 = float(input())
nota2 = float(input())
promedio = (nota1 + nota2) / 2
print("Promedio:", promedio)"""


# ---------------------------------------------------------------- ejecutor
def test_ejecuta_con_entrada_estandar():
    r = ejecutar_python(SOLUCION, entrada="4\n3")
    assert r.ok and coincide_salida(r.salida, "Promedio: 3.5")


def test_detecta_error_de_nombre():
    r = ejecutar_python("print(total)")
    assert not r.ok and r.error_tipo == "NameError" and "total" in r.error_mensaje


def test_detecta_error_de_sintaxis():
    r = ejecutar_python("if x > 3\n    print(x)")
    assert not r.ok and r.error_tipo == "SyntaxError"


def test_corta_ciclo_infinito():
    r = ejecutar_python("while True:\n    pass", limite_s=1)
    assert not r.ok and r.error_tipo == "TiempoAgotado"


def test_faltan_datos_de_entrada():
    r = ejecutar_python("a = input()\nb = input()", entrada="1")
    assert not r.ok and r.error_tipo == "EOFError" and "input()" in r.error_mensaje


# ---------------------------------------------------------------- filtro de fuga
def test_bloquea_solucion_literal():
    mensaje = "Aquí tienes:\n```python\n" + SOLUCION + "\n```"
    assert contiene_solucion(mensaje, SOLUCION)


def test_bloquea_solucion_con_otro_formato():
    mensaje = "Prueba con promedio=(nota1+nota2)/2 y luego print('Promedio:',promedio)  # listo\nnota1 = float( input() )"
    assert contiene_solucion(mensaje, SOLUCION)


def test_permite_pista_y_ejemplo_analogo():
    pista = "¿Qué operación necesitas para combinar las dos notas antes de dividir?"
    analogo = "Mira este caso distinto:\n```python\nlargo = 5\nancho = 2\narea = largo * ancho\n```"
    assert not contiene_solucion(pista, SOLUCION)
    assert not contiene_solucion(analogo, SOLUCION)


def test_tildes_y_enie_salen_bien():
    """En Windows la salida se rompía ("a�os") porque -I ignora PYTHONIOENCODING."""
    from core.ejecutor import ejecutar_python
    r = ejecutar_python('print("Omar tiene 33 años, ¿qué más?")\nprint(input())', "canción", 5)
    assert r.salida.strip() == "Omar tiene 33 años, ¿qué más?\ncanción"
