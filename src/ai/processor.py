import whisper
from llama_cpp import Llama
import os
import json
from huggingface_hub import hf_hub_download
import datetime

class AIProcessor:
    def __init__(self, model_path: str = None):
        print("Loading Whisper model...")
        self.whisper_model = whisper.load_model("base")
        
        print("Loading TinyLlama model...")
        if model_path and os.path.exists(model_path):
            self.llm_path = model_path
        else:
            print("Model path not found, downloading TinyLlama-1.1B-Chat-v1.0.Q4_K_M.gguf...")
            # Extract directory from model_path if available to use as local_dir
            local_dir = os.path.dirname(model_path) if model_path else "models"
            
            self.llm_path = hf_hub_download(
                repo_id="TheBloke/TinyLlama-1.1B-Chat-v1.0-GGUF",
                filename="tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf",
                local_dir=local_dir,
                local_dir_use_symlinks=False,
                cache_dir=os.path.join(local_dir, ".cache")
            )
        
        self.llm = Llama(model_path=self.llm_path, n_ctx=2048, verbose=False)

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
        print(f"Generating metadata with TinyLlama (Input Language: {language})...")
        
        # Truncate transcript to avoid context limit (approx chars)
        # TinyLlama has 2048 context. Reserve ~512 for output + prompt. 
        # Leave ~1500 tokens for input. 1 token ~= 4 chars => 6000 chars.
        # Conservatively using 4000 chars.
        safe_transcript = transcript[:4000]
        
        # Very strict/direct prompt to avoid roleplay hallucinations
        prompt = f"""<|system|>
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
</s>
<|user|>
Transcripción del video:
"{safe_transcript}"

Genera los metadatos siguiendo el formato exacto arriba.
</s>
<|assistant|>"""

        output = self.llm(
            prompt, 
            max_tokens=256, # Reduced max tokens to prevent rambling
            stop=["</s>"], 
            echo=False,
            temperature=0.1, # Critical: Low temp to stop hallucinations
            top_p=0.9,
            repeat_penalty=1.1 # Penalize repetition
        )
        
        text = output['choices'][0]['text']
        print(f"LLM Output: {text}") # Debug print
        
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
            
            # Check for section headers (More strict to avoid false positives)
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
                metadata["summary"] += " " + line
            elif current_section == "keywords":
                metadata["keywords"] += ", " + line

        # Cleanup
        metadata["title"] = metadata["title"].strip()
        metadata["summary"] = metadata["summary"].strip()
        metadata["keywords"] = metadata["keywords"].strip()
        
        # Heuristic Fallback: If no summary was found, treat the whole text as summary if it's not too short
        # This handles cases where the model forgets the "RESUMEN:" tag
        if not metadata["summary"] and len(text.strip()) > 10:
             # Use the raw text, but try to exclude typical hallucinated tag-like starts if possible, 
             # or just take it as is if it looks like natural text.
             cleaned_text = text.replace("TITULO:", "").replace("RESUMEN:", "").replace("KEYWORDS:", "").strip()
             metadata["summary"] = cleaned_text

        # 3. Filter placeholder titles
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
