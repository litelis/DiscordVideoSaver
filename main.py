import os

# Set Hugging Face cache to local directory to avoid permission errors
os.environ["HF_HOME"] = os.path.abspath("models/.cache")

from src.bot import start_bot

if __name__ == "__main__":
    try:
        start_bot()
    except KeyboardInterrupt:
        print("Bot stopped by user.")
    