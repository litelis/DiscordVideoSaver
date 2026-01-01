# Discord Video AI Bot 🤖

Este bot de Discord descarga videos de Instagram, los transcribe usando **Whisper**, genera resúmenes y títulos con **TinyLlama** (Inteligencia Artificial local), y ofrece enlaces de visualización públicos usando **localtunnel** (loca.lt).

## Características

- 📥 **Descarga Automática**: Detecta enlaces de Instagram enviados por usuarios autorizados.
- 🧠 **IA Inteligente**: 
  - Transcripción de audio a texto (Whisper).
  - Resumen, Título y generación de Keywords (TinyLlama 1.1B).
- 🔍 **Búsqueda Avanzada**: Comando `/video` para buscar en tu biblioteca local por contenido.
- 🌍 **Acceso Público**: Comando `/videoid` genera un enlace directo para ver o descargar el video desde cualquier lugar (túnel localtunnel).
- 📤 **Envío Directo**: Comando `/videosend` para enviar el archivo de video directamente a Discord.
- 🔄 **Cola de Procesamiento**: Gestiona múltiples solicitudes secuencialmente.
- 🔄 **Reprocesamiento**: Comando `/remake` para reprocesar videos existentes (solo usuarios autorizados).

## Requisitos Previos

- Python 3.8 o superior.
- [FFmpeg](https://ffmpeg.org/download.html) instalado y añadido al PATH (necesario para yt-dlp y whisper).

## Instalación & Uso ⚡

1. Clona o descarga este repositorio.
2. Ejecuta el instalador:
   ```bash
   python install.py
   ```
   Sigue las instrucciones en pantalla para configurar el bot.

3. **Iniciar el Bot**:
   ```bash
   .venv\Scripts\python main.py
   ```

## Estructura del Proyecto

- `src/`: Código fuente organizado por módulos.
  - `ai/`: Lógica de Inteligencia Artificial (Whisper/Llama).
  - `services/`: Servicios principales (Descarga, Cola).
  - `data/`: Gestión de Base de Datos.
  - `network/`: Servidor Web y Túnel Serveo.
  - `bot.py`: Lógica del bot de Discord.
- `main.py`: Punto de entrada.
- `install.py`: Script de configuración automática.
- `downloads/`: Videos descargados.
- `models/`: Modelos de IA.

---
Creado para la gestión de videos con IA.
