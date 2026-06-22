# esp32-mcp

Servidor MCP local que conecta agentes de IA (Gemini en Antigravity, Claude, etc.) con una ESP32 real para escribir, ejecutar y depurar código MicroPython de forma autónoma, sin copiar y pegar manualmente entre el chat y el monitor serie.

## Qué hace

Expone un conjunto de herramientas MCP que un agente puede llamar directamente: escribir un script, mandarlo a ejecutar en la ESP32 por USB, leer la respuesta real del puerto serie (datos o errores), y decidir si corregir y volver a intentar. El código siempre corre en el microcontrolador; lo que automatiza el servidor es el transporte de información entre el agente y la placa.

## Requisitos

- Python 3.10 o superior (Miniconda/Anaconda funciona sin problema).
- Una ESP32 con firmware MicroPython ya flasheado.
- Un cliente con soporte MCP (Antigravity, Claude Desktop, Cursor, etc.).

## Instalación

Clonar el repositorio:

```
git clone https://github.com/<tu-usuario>/esp32-mcp.git
cd esp32-mcp
```

Instalar dependencias:

```
pip install -r requirements.txt
```

Si la ESP32 todavía no tiene MicroPython, flashearla una vez con esptool y el firmware descargado de micropython.org. Si ya la has usado con Thonny, este paso no es necesario.

## Configuración

Conectar la ESP32 por USB y cerrar cualquier otro programa que pueda tener el puerto serie abierto (Thonny, monitor serie del IDE de Arduino), ya que solo un proceso puede usarlo a la vez.

Abrir `mcp_server_esp32.py`. La variable `PUERTO` trae un valor de respaldo; se puede dejar así y usar la herramienta `esp32_detectar_puerto()` al iniciar la sesión, o fijarlo a mano si se prefiere.

Registrar el servidor en el cliente MCP. En Antigravity: menú "..." del panel del agente → MCP Servers → Manage MCP Servers → View raw config, y agregar:

```json
{
  "mcpServers": {
    "esp32-loop": {
      "command": "RUTA_A_TU_PYTHON/python",
      "args": ["RUTA_COMPLETA/esp32-mcp/mcp_server_esp32.py"]
    }
  }
}
```

Usar la ruta completa al intérprete de Python del entorno donde se instalaron las dependencias (con `where python` o `which python` tras activarlo), no solo `"python"`, para evitar que el cliente use otro intérprete sin los paquetes instalados. Guardar el archivo y dar Refresh en la lista de servidores MCP.

## Herramientas disponibles

- `esp32_detectar_puerto()`: identifica el puerto serie de la ESP32 entre los conectados y lo fija como activo.
- `esp32_test(codigo)`: ejecuta código MicroPython en RAM, sin guardarlo en flash, y devuelve la salida real del puerto serie. Para iterar rápido.
- `esp32_deploy(codigo, segundos)`: guarda el código como `main.py`, reinicia la placa y devuelve lo que imprime al arrancar.
- `esp32_serial_ahora(segundos)`: escucha el puerto serie sin reiniciar ni modificar nada en la placa.
- `esp32_archivos()`: lista los archivos guardados en la ESP32.
- `esp32_borrar(nombre_archivo)`: borra un archivo de la ESP32, por ejemplo para dejarla limpia antes del siguiente grupo.
- `esp32_info()`: frecuencia del CPU y memoria libre/usada de la placa.

## Uso

Ejemplo de prompt una vez conectado el servidor:

> "Detecta el puerto de la ESP32, escribe un script que lea un sensor en GPIO34 e imprima el valor cada segundo, pruébalo con esp32_test, y si hay un error corrígelo tú mismo hasta que funcione."

## Archivo de referencia

`esp32_main.py` contiene un ejemplo completo de MicroPython (lectura de un sensor MAX6675 por SPI manual y un servidor web simple en la red WiFi local) que puede usarse como base de partida o como respaldo si la generación en vivo no termina a tiempo.

## Notas

El servidor depende de `mpremote` para hablar con la placa y de `pyserial` para leer el puerto serie directamente; ambos deben estar instalados en el mismo entorno de Python que se apunta en la configuración del cliente MCP.
