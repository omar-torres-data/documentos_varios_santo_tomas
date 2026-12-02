"""Ejecución del código Python del estudiante en un subproceso con tiempo límite.

⚠️ Solo para uso LOCAL (preproyecto). No es un sandbox seguro para usuarios remotos:
la versión futura debe ejecutar en el navegador (Pyodide) o en contenedores aislados.
"""

import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

MAX_CHARS_SALIDA = 2000


@dataclass
class ResultadoEjecucion:
    ok: bool
    salida: str = ""
    error_tipo: str | None = None      # p. ej. "NameError", "SyntaxError", "TiempoAgotado"
    error_mensaje: str = ""

    def resumen(self) -> str:
        """Texto breve para enviarle al copiloto."""
        if self.ok:
            return f"Se ejecutó sin errores. Salida:\n{self.salida or '(sin salida)'}"
        return f"{self.error_tipo}: {self.error_mensaje}\nSalida antes del error:\n{self.salida or '(sin salida)'}"


def _recortar(texto: str) -> str:
    return texto if len(texto) <= MAX_CHARS_SALIDA else texto[:MAX_CHARS_SALIDA] + "\n…[recortado]"


def _ultima_linea_error(stderr: str) -> tuple[str, str]:
    """De un traceback, obtiene ('NameError', "name 'x' is not defined")."""
    lineas = [l for l in stderr.strip().splitlines() if l.strip()]
    if not lineas:
        return "Error", "el programa terminó con error"
    ultima = lineas[-1].strip()
    if ":" in ultima:
        tipo, mensaje = ultima.split(":", 1)
        if tipo.replace(".", "").isidentifier():
            return tipo.split(".")[-1], mensaje.strip()
    return "Error", ultima


def ejecutar_python(codigo: str, entrada: str = "", limite_s: float = 5) -> ResultadoEjecucion:
    """Ejecuta `codigo` pasando `entrada` por la entrada estándar (lo que leería input())."""
    if not codigo.strip():
        return ResultadoEjecucion(ok=False, error_tipo="SinCodigo", error_mensaje="no hay código para ejecutar")
    entorno = {"PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", "SYSTEMROOT": os.environ.get("SYSTEMROOT", "")}
    with tempfile.TemporaryDirectory() as carpeta:
        archivo = Path(carpeta) / "estudiante.py"
        archivo.write_text(codigo, encoding="utf-8")
        try:
            proceso = subprocess.run(
                # -I (aislado) ignora las variables PYTHON*: el UTF-8 se activa con -X utf8,
                # si no, en Windows las tildes y la ñ salen rotas ("a�os")
                [sys.executable, "-I", "-X", "utf8", str(archivo)],
                input=entrada if entrada.endswith("\n") or not entrada else entrada + "\n",
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                timeout=limite_s, cwd=carpeta, env=entorno,
            )
        except subprocess.TimeoutExpired as e:
            salida = e.stdout.decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
            return ResultadoEjecucion(
                ok=False, salida=_recortar(salida), error_tipo="TiempoAgotado",
                error_mensaje=f"el programa tardó más de {limite_s:g} s (¿un ciclo que nunca termina?)",
            )
    if proceso.returncode == 0:
        return ResultadoEjecucion(ok=True, salida=_recortar(proceso.stdout))
    tipo, mensaje = _ultima_linea_error(proceso.stderr)
    if tipo == "EOFError":
        mensaje = "el programa pidió más datos con input() de los que trae la entrada de ejemplo"
    return ResultadoEjecucion(ok=False, salida=_recortar(proceso.stdout), error_tipo=tipo, error_mensaje=mensaje)


def coincide_salida(obtenida: str, esperada: str) -> bool:
    """Compara salidas ignorando espacios al final de cada línea y líneas vacías al final."""
    normalizar = lambda t: "\n".join(l.rstrip() for l in (t or "").strip().splitlines())
    return bool(esperada.strip()) and normalizar(obtenida) == normalizar(esperada)
