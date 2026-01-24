import whisper
import ollama
import os
import json
import datetime

class AIProcessor:
    def __init__(self, ollama_model: str = "llama3.2", ollama_base_url: str = "http://localhost:11434"):
        print("Loading Whisper model...")
        self.whisper_model = whisper.load_model("base")
        
        print(f"Configuring Ollama with model: {ollama_model}...")
        self.ollama_model = ollama_model
        self.ollama_base_url = ollama_base_url
        
        # Verify Ollama is running
        try:
            ollama.list()
            print(f"✓ Ollama connection verified")
        except Exception as e:
            print(f"⚠ Warning: Could not connect to Ollama at {ollama_base_url}")
            print(f"  Make sure Ollama is installed and running: {e}")
            print(f"  Download from: https://ollama.ai")
            print(f"  Run: ollama pull {ollama_model}")

    def transcribe(self, audio_path: str) -> dict:
        # Create logs folder if it doesn't exist
        logs_dir = "logs"
        if not os.path.exists(logs_dir):
            os.makedirs(logs_dir)

        # Get current date for log filename
        today = datetime.date.today().isoformat()
        log_filename = f"log({today}).txt"
        log_path = os.path.join(logs_dir, log_filename)

        # Log transcription start
        start_time = datetime.datetime.now()
        with open(log_path, "a", encoding="utf-8") as log_file:
            log_file.write(f"{start_time} - Starting transcription for audio: {audio_path}\n")

        print(f"Transcribing {audio_path}...")
        result = self.whisper_model.transcribe(audio_path)

        # Log transcription end
        end_time = datetime.datetime.now()
        with open(log_path, "a", encoding="utf-8") as log_file:
            log_file.write(f"{end_time} - Finished transcription for audio: {audio_path}\n")

        return {"text": result["text"], "language": result["language"]}

    def generate_metadata(self, transcript: str, language: str = "en") -> dict:
        print(f"Generating metadata with Ollama {self.ollama_model} (Input Language: {language})...")
        
        # Truncate transcript to avoid context limit
        # Ollama llama3.2 has 128k context but we keep it conservative for speed
        # Using ~4000 chars for reasonable response time
        safe_transcript = transcript[:4000]
        
        # Strict prompt to generate metadata based on transcript
        prompt = f"""<system>
Eres un asistente de procesamiento de video. Tu ÚNICA tarea es analizar la transcripción proporcionada y generar metadatos EXACTOS basados SOLO en el contenido de la transcripción.

INSTRUCCIONES ESTRICTAS:
- NO inventes información que no esté en la transcripción
- NO agregues comentarios adicionales
- NO hables de temas no relacionados
- Responde ÚNICAMENTE con el formato exacto especificado
- Usa SOLO información de la transcripción
- Si no hay suficiente información, usa valores genéricos pero REALES

FORMATO DE RESPUESTA EXACTO (copia este formato exactamente):
TITULO: [título corto basado en transcripción]
RESUMEN: [resumen de exactamente 2 frases]
KEYWORDS: [3 palabras clave separadas por comas]
</system>
<user>
Transcripción del video:
"{safe_transcript}"

Genera los metadatos siguiendo el formato exacto arriba.
</user>
<assistant>"""

        try:
            # call Ollama API
            response = ollama.generate(
                model=self.ollama_model,
                prompt=prompt,
                options={
                    'temperature': 0.1,
                    'num_predict': 256,
                    'stop': ['</assistant>']
                }
            )
            
            text = response['response']
            print(f"Ollama Output: {text}")

        except Exception as e:
            print(f"Error calling Ollama: {e}")
            return {
                "title": "Error de Procesamiento",
                "summary": f"No se pudo generar metadata: {e}",
                "keywords": "error"
            }
        
        metadata = {
            "title": "Título Desconocido",
            "summary": "",
            "keywords": "ninguna"
        }
        
        current_section = None
        
        lines = text.split('\n')
        # First pass: Look for structured tags
        for line in lines:
            line = line.strip()
            if not line: continue
            
            low_line = line.lower()
            
            #Check for section headers (More strict to avoid false positives)
            if line.upper().startswith("TITULO:") or line.upper().startswith("TÍTULO:") or line.startswith("Title:"):
                 current_section = "title"
                 content = line.split(":", 1)[1].strip()
                 if content: metadata["title"] = content
                 continue
                 
            elif line.upper().startswith("RESUMEN:") or line.startswith("Summary:"):
                 current_section = "summary"
                 content = line.split(":", 1)[1].strip()
                 if content: metadata["summary"] = content
                 continue
                 
            elif line.upper().startswith("KEYWORDS:") or line.startswith("Palabras clave:") or line.startswith("Keywords:"):
                 current_section = "keywords"
                 content = line.split(":", 1)[1].strip()
                 if content: metadata["keywords"] = content
                 continue

            # Append content to current section
            if current_section == "title":
                metadata["title"] += " " + line
            elif current_section == "summary":
                metadata["summary"] +=  " " + line
            elif current_section == "keywords":
                metadata["keywords"] += ", " + line

        # Cleanup
        metadata["title"] = metadata["title"].strip()
        metadata["summary"] = metadata["summary"].strip()
        metadata["keywords"] = metadata["keywords"].strip()
        
        # Heuristic Fallback: If no summary was found, treat the whole text as summary if it's not too short
        # This handles cases where the model forgets the "RESUMEN:" tag
        if not metadata["summary"] and len(text.strip()) > 10:
             # Use the raw text, but try to exclude typical hallucinated tag-like starts if  possible, 
             # or just take it as is if it looks like natural text.
             cleaned_text = text.replace("TITULO:", "").replace("RESUMEN:", "").replace("KEYWORDS:", "").strip()
             metadata["summary"] = cleaned_text

        # Filter placeholder titles
        bad_titles = ["el título del video", "tu título aquí", "unknown title", "título desconocido"]
        if metadata["title"].lower() in bad_titles:
             metadata["title"] = "Video Procesado"

        if not metadata["summary"]:
             metadata["summary"] = "No se pudo generar el resumen automáticamente."

        # Auto-tagging
        auto_tags = ["roblox", "juego", "steam", "pc"]
        found_tags = []
        transcript_lower = transcript.lower()
        
        for tag in auto_tags:
            if tag in transcript_lower:
                found_tags.append(tag)
        
        if found_tags:
            current_kws = metadata["keywords"]
            if current_kws and current_kws.lower() != "none" and current_kws.lower() != "ninguna":
                metadata["keywords"] = current_kws + ", " + ", ".join(found_tags)
            else:
                metadata["keywords"] = ", ".join(found_tags)
                
        return metadata
