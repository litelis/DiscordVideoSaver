# Discord Video AI Bot 🤖

**Bot de Discord con Inteligencia Artificial local** que descarga videos de Instagram, los transcribe con **Whisper**, y genera resúmenes y títulos con **Ollama (Llama 3.2)**.

## ✨ Características

- 📥 **Descarga Automática**: Detecta enlaces de Instagram enviados por usuarios autorizados
- 🧠 **IA Inteligente Local**:
  - 🎤 Transcripción de audio a texto (Whisper)
  - 📝 Generación de resumen, título y keywords (Ollama Llama 3.2)
- 🔍 **Búsqueda Avanzada**: Comando `/video` para buscar en tu biblioteca por contenido
- 🌍 **Acceso Público**: Comando `/videoid` genera enlace directo para ver o descargar videos
- 📤 **Envío Directo**: Comando `/videosend` para enviar el archivo directamente a Discord
- 🔄 **Cola de Procesamiento**: Gestiona múltiples solicitudes secuencialmente
- 🔄 **Reprocesamiento**: Comando `/remake` para reprocesar videos existentes (usuarios autorizados). Si el video falta en la carpeta, lo re-descarga automáticamente en la misma carpeta sin crear una nueva.

## 📋 Requisitos Previos

1. **Python 3.8 o superior**
2. **FFmpeg**: Instalado y añadido al PATH
   - Windows: [Descargar FFmpeg](https://ffmpeg.org/download.html)
   - Linux: `sudo apt install ffmpeg`
   - Mac: `brew install ffmpeg`

3. **Ollama**: Motor de IA local para Llama 3.2
   - Descarga desde [https://ollama.ai](https://ollama.ai)
   - Instala el modelo: `ollama pull llama3.2`
   - Verifica que esté corriendo: `ollama list`

## ⚡ Instalación & Uso

### 1. Preparación

```bash
# Clona o descarga este repositorio
cd DiscordVideoSaver-main
```

### 2. Instalación Automática

```bash
python install.py
```

El instalador:
- Crea un entorno virtual (`.venv`) automáticamente
- Instala todas las dependencias de Python
- Te solicitará configurar tu token de Discord y ID de usuario

### 3. Configuración Manual de config.json (Opcional)

Si necesitas editar la configuración, abre `config.json`:

```json
{
    "DISCORD_TOKEN": "TU_TOKEN_AQUÍ",
    "AUTHORIZED_USER_IDS": [123456789],
    "PORT": 8080,
    "SERVE_HOST": "serveo.net",
    "OLLAMA_MODEL": "llama3.2",
    "OLLAMA_BASE_URL": "http://localhost:11434"
}
```

### 4. Iniciar el Bot

#### Windows:
```bash
.venv\Scripts\python main.py
```

#### Linux/Mac:
```bash
.venv/bin/python main.py
```

O activa el entorno virtual primero:

#### Windows:
```bash
.venv\Scripts\activate
python main.py
```

#### Linux/Mac:
```bash
source .venv/bin/activate
python main.py
```

## 🎮 Comandos del Bot

| Comando | Descripción |
|---------|-------------|
| `/video <query>` | Busca videos en tu biblioteca por palabra clave o contenido |
| `/videoid <id>` | Obtiene un video específico por su ID con enlace público |
| `/videosend <id>` | Envía el archivo de video directamente a Discord |
| `/remake <ids>` | Reprocesa videos (solo usuarios autorizados). IDs separados por comas |

**Detección Automática**: El bot detecta automáticamente enlaces de Instagram enviados por usuarios autorizados y los procesa.

## 📁 Estructura del Proyecto

```
DiscordVideoSaver-main/
├── src/
│   ├── ai/               # Lógica de IA (Whisper + Ollama)
│   │   └── processor.py
│   ├── services/         # Servicios principales
│   │   ├── downloader.py # Descarga de videos
│   │   └── queue_manager.py # Cola de procesamiento
│   ├── data/             # Gestión de base de datos
│   │   └── database.py
│   ├── network/          # Servidor web y túnel
│   │   ├── server.py
│   │   └── tunnel.py
│   └── bot.py            # Lógica principal del bot de Discord
├── downloads/            # Videos descargados (generado automáticamente)
├── logs/                 # Logs del sistema (generado automáticamente)
├── main.py               # Punto de entrada
├── install.py            # Script de instalación automática
├── requirements.txt      # Dependencias de Python
└── config.json           # Configuración del bot (generado por install.py)
```

## 🔧 Solución de Problemas

### El bot no se inicia

1. **Verifica que Ollama esté corriendo**: `ollama list`
2. **Verifica que el modelo esté descargado**: `ollama pull llama3.2`
3. **Comprueba el token de Discord** en `config.json`

### Error al descargar videos

- Asegúrate de que **FFmpeg** esté instalado y en el PATH
- Prueba con otro enlace de Instagram

### Error de Ollama Connection

- Verifica que Ollama esté ejecutándose: `ollama serve` (si no está como servicio)
- Confirma que `OLLAMA_BASE_URL` en `config.json` sea correcto: `http://localhost:11434`

### Dependencias no se instalan

- Asegúrate de tener Python 3.8 o superior: `python --version`
- Intenta instalar manualmente: `.venv\Scripts\pip install -r requirements.txt`

## 🚀 Tecnologías Utilizadas

- **Discord.py**: Interaction con Discord
- **yt-dlp**: Descarga de videos de Instagram
- **Whisper**: Transcripción de audio a texto
- **Ollama**: Motor de IA local para Llama 3.2
- **aiohttp**: Servidor web asíncrono
- **aiosqlite**: Base de datos SQLite asíncrona
- **Serveo/LocalTunnel**: Túneles públicos para compartir videos

## 📝 Notas

- Los videos se almacenan localmente en la carpeta `downloads/`
- Los metadatos se guardan en una base de datos SQLite (`videos.db`)
- Los logs se guardan en `logs/log(YYYY-MM-DD).txt`
- El procesamiento de IA se realiza de forma asíncrona en cola

---

**Creado para la gestión inteligente de videos con IA local** 🎥✨
