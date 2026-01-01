import whisper
from llama_cpp import Llama
import os
import json
from huggingface_hub import hf_hub_download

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
        print(f"Transcribing {audio_path}...")
        result = self.whisper_model.transcribe(audio_path)
        return {"text": result["text"], "language": result["language"]}

    def generate_metadata(self, transcript: str, language: str = "en") -> dict:
        print(f"Generating metadata with TinyLlama (Input Language: {language})...")
        
        # Truncate transcript to avoid context limit
        safe_transcript = transcript[:2500]
        
        # Ultra-strict prompt - simpler format to reduce hallucinations
        prompt = f"""<|system|>
Eres un asistente que resume videos. Debes crear un resumen breve basado SOLO en la transcripción.
REGLAS:
- NO inventes información
- NO menciones "transcripción" o "video" en el resumen
- Escribe máximo 2-3 frases en español
- Sé directo y claro
</s>
