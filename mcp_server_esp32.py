"""
Servidor MCP local para el loop autonomo ESP32.

Herramientas que expone a Gemini (Antigravity):
  - esp32_detectar_puerto(): busca el puerto serie de la ESP32 entre los conectados
    y lo fija como puerto activo para las demas herramientas.
  - esp32_test(codigo): ejecuta codigo MicroPython en RAM (no se guarda) y devuelve
    la salida real del puerto serie, incluyendo errores.
  - esp32_deploy(codigo, segundos): guarda el codigo como main.py (persiste tras
    reiniciar), reinicia la placa y devuelve lo que imprime al arrancar.
  - esp32_serial_ahora(segundos): escucha el puerto serie sin tocar nada, util para
    ver que esta pasando a media demo sin reiniciar ni redeployar.
  - esp32_archivos(): lista los archivos guardados en la ESP32.
  - esp32_borrar(nombre_archivo): borra un archivo de la ESP32 (ej. main.py) para
    dejarla limpia antes del siguiente grupo.
  - esp32_info(): frecuencia del CPU y memoria libre/usada de la placa.

Antes de la clase:
  pip install mcp mpremote pyserial
  Probar esp32_detectar_puerto() una vez; si no identifica la placa, fijar PUERTO
  a mano mas abajo.
"""

import os
import tempfile
import subprocess
import time

import serial
import serial.tools.list_ports
from mcp.server.fastmcp import FastMCP

PUERTO = "COM5"  # valor de respaldo; esp32_detectar_puerto lo puede sobrescribir
BAUDIOS = 115200

PISTAS_USB = ["CP210", "CH340", "CH9102", "Silicon Labs", "USB-SERIAL", "USB Serial", "wch.cn"]

mcp = FastMCP("esp32-loop")


def _mpremote(args, timeout=20):
    cmd = ["mpremote", "connect", PUERTO] + args
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return (r.stdout + r.stderr).strip() or "(sin salida)"
    except FileNotFoundError:
        return "ERROR: 'mpremote' no esta instalado. Ejecuta: pip install mpremote"
    except subprocess.TimeoutExpired:
        return "ERROR: tiempo de espera agotado comunicando con la ESP32."


def _leer_serial(segundos):
    try:
        with serial.Serial(PUERTO, BAUDIOS, timeout=1) as ser:
            datos = b""
            fin = time.time() + segundos
            while time.time() < fin:
                chunk = ser.read(256)
                if chunk:
                    datos += chunk
            return datos.decode(errors="replace").strip() or "(sin salida en el puerto serie)"
    except Exception as e:
        return "ERROR leyendo el puerto serie: {}".format(e)


@mcp.tool()
def esp32_detectar_puerto() -> str:
    """Busca entre los puertos serie conectados uno que parezca un adaptador USB tipico
    de ESP32 (CP210x, CH340, etc.) y lo fija como puerto activo para las demas
    herramientas. Si encuentra varios candidatos o ninguno, devuelve la lista completa
    para elegir a mano."""
    global PUERTO
    puertos = list(serial.tools.list_ports.comports())
    candidatos = [
        p for p in puertos
        if any(pista.lower() in (p.description or "").lower() for pista in PISTAS_USB)
    ]
    if len(candidatos) == 1:
        PUERTO = candidatos[0].device
        return "Puerto detectado y fijado: {} ({})".format(PUERTO, candidatos[0].description)
    listado = "\n".join(
        "{} - {}".format(p.device, p.description) for p in puertos
    ) or "(no se detecto ningun puerto serie)"
    if len(candidatos) > 1:
        return "Hay varios candidatos, fija el puerto correcto manualmente:\n{}".format(listado)
    return "No se identifico un adaptador conocido. Puertos disponibles:\n{}".format(listado)


@mcp.tool()
def esp32_test(codigo: str) -> str:
    """Ejecuta codigo MicroPython directamente en la RAM de la ESP32 (sin guardarlo
    en flash) y devuelve la salida real del puerto serie, incluyendo tracebacks si
    el codigo falla. Usalo para probar y corregir antes de esp32_deploy."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
        f.write(codigo)
        ruta = f.name
    try:
        return _mpremote(["run", ruta], timeout=25)
    finally:
        os.remove(ruta)


@mcp.tool()
def esp32_deploy(codigo: str, segundos: int = 10) -> str:
    """Guarda el codigo como main.py en la ESP32 (persiste tras reiniciar), reinicia
    la placa y devuelve lo que imprime durante los primeros 'segundos' al arrancar:
    util para confirmar que el WiFi conecto, ver la IP asignada, o detectar un error."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
        f.write(codigo)
        ruta = f.name
    try:
        copia = _mpremote(["fs", "cp", ruta, ":main.py"], timeout=20)
        _mpremote(["reset"], timeout=10)
        boot = _leer_serial(segundos)
        return "Copiado a main.py:\n{}\n\nSalida tras reiniciar:\n{}".format(copia, boot)
    finally:
        os.remove(ruta)


@mcp.tool()
def esp32_serial_ahora(segundos: int = 5) -> str:
    """Escucha el puerto serie tal como esta, sin reiniciar ni modificar nada en la
    ESP32. Util para ver que esta imprimiendo a media demo sin interrumpir lo que
    ya esta corriendo."""
    return _leer_serial(segundos)


@mcp.tool()
def esp32_archivos() -> str:
    """Lista los archivos presentes en la memoria de la ESP32."""
    return _mpremote(["fs", "ls"], timeout=15)


@mcp.tool()
def esp32_borrar(nombre_archivo: str) -> str:
    """Borra un archivo de la ESP32 (por ejemplo main.py) para dejarla limpia antes
    del siguiente grupo o de una nueva demo."""
    return _mpremote(["fs", "rm", ":{}".format(nombre_archivo)], timeout=15)


_SCRIPT_INFO = """
import machine, gc
gc.collect()
print('Frecuencia CPU:', machine.freq(), 'Hz')
print('Memoria libre:', gc.mem_free(), 'bytes')
print('Memoria usada:', gc.mem_alloc(), 'bytes')
"""


@mcp.tool()
def esp32_info() -> str:
    """Devuelve datos basicos de la placa: frecuencia del CPU y memoria libre/usada.
    Util para mostrar que es un microcontrolador real con recursos limitados."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
        f.write(_SCRIPT_INFO)
        ruta = f.name
    try:
        return _mpremote(["run", ruta], timeout=15)
    finally:
        os.remove(ruta)


if __name__ == "__main__":
    mcp.run()
