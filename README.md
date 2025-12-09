# Monitor Serial Bluetooth (HC-06) - PyQt6

Aplicación de escritorio en Python para comunicarse con un módulo Bluetooth clásico HC-06 mediante un puerto serie (COM). Incluye selección de puerto y baudrate, envío/recepción de mensajes y botones de presets personalizables.

## Requisitos
- Python 3.10+
- Windows con el dispositivo HC-06 emparejado y asignado a un puerto COM.

## Instalación
1. Crear entorno virtual e instalar dependencias
```
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

2. Ejecutar la aplicación
```
py run.py
```

## Características
- Descubre puertos COM disponibles.
- Selección de baudrate (9600 por defecto, típico en HC-06).
- Conectar/Desconectar.
- Panel de log para mensajes entrantes y eventos.
- Campo de entrada para enviar mensajes arbitrarios.
- Gestión de presets (botones) para enviar mensajes predefinidos.
- Persistencia de presets en archivo JSON local.

## Estructura
```
src/
  app/
    __init__.py
    gui.py
    serial_manager.py
    presets.py
run.py
```

## Notas
- HC-06 es Bluetooth clásico (SPP). Una vez emparejado, Windows crea un puerto COM. Esta app se conecta a ese COM via pyserial, por eso aquí sí aplica el baudrate.
- Si tu módulo usa otro baudrate, cámbialo en la UI.

## Empaquetado (opcional)
Puedes usar pyinstaller:
```
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed run.py
```
El ejecutable quedará en `dist/`.
