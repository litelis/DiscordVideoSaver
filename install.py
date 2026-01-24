import os
import sys
import subprocess
import venv
import json

# Configuration
VENV_DIR = ".venv"
REQUIREMENTS_FILE = "requirements.txt"
CONFIG_FILE = "config.json"

def print_step(step):
    print(f"\n{'='*50}\n{step}\n{'='*50}")

def create_venv():
    print_step(f"Checking Virtual Environment: {VENV_DIR}")
    if not os.path.exists(VENV_DIR):
        print("Creating virtual environment...")
        venv.create(VENV_DIR, with_pip=True)
        print("Virtual environment created.")
    else:
        print("Virtual environment already exists.")

def get_venv_python():
    if sys.platform == "win32":
        return os.path.join(VENV_DIR, "Scripts", "python.exe")
    else:
        return os.path.join(VENV_DIR, "bin", "python")

def install_dependencies():
    print_step("Installing Dependencies")
    python_executable = get_venv_python()
    pip_executable = os.path.join(os.path.dirname(python_executable), "pip")

    subprocess.check_call([python_executable, "-m", "pip", "install", "--upgrade", "pip"])
    subprocess.check_call([pip_executable, "install", "-r", REQUIREMENTS_FILE])
    
    print("Dependencies installed.")

def setup_config():
    print_step("Configuring Bot")
    
    config_data = {
        "DISCORD_TOKEN": "YOUR_TOKEN_HERE",
        "AUTHORIZED_USER_IDS": [],
        "PORT": 8080,
        "SERVE_HOST": "serveo.net",
        "OLLAMA_MODEL": "llama3.2",
        "OLLAMA_BASE_URL": "http://localhost:11434"
    }

    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r') as f:
                current_config = json.load(f)
                config_data.update(current_config)
        except json.JSONDecodeError:
            print("Warning: config.json is corrupt. Creating a new one.")

    # Interactive Setup for Token
    if config_data["DISCORD_TOKEN"] == "YOUR_TOKEN_HERE" or not config_data["DISCORD_TOKEN"]:
        token = input("Enter your Discord Bot Token: ").strip()
        if token:
            config_data["DISCORD_TOKEN"] = token
    
    # Interactive Setup for User ID
    if not config_data["AUTHORIZED_USER_IDS"]:
        try:
            uid_str = input("Enter your Discord User ID (for authorization): ").strip()
            if uid_str:
                uid = int(uid_str)
                config_data["AUTHORIZED_USER_IDS"].append(uid)
        except ValueError:
            print("Invalid User ID format. You can add it manually to config.json later.")

    with open(CONFIG_FILE, 'w') as f:
        json.dump(config_data, f, indent=4)
    
    print(f"Configuration saved to {CONFIG_FILE}")


def main():
    print("Starting Installation...")
    try:
        create_venv()
        install_dependencies()
        setup_config()
        
        print_step("✓ Installation Complete!")
        print("\n" + "="*50)
        print("IMPORTANT: Before starting the bot, make sure Ollama is installed and running!")
        print("="*50)
        print("\n1. Install Ollama from: https://ollama.ai")
        print("2. Pull the llama3.2 model: ollama pull llama3.2")
        print("3. Verify Ollama is running: ollama list")
        print("\n" + "="*50)
        
        print_step("Installation Complete!")
        print(f"To start the bot, run:\n{get_venv_python()} main.py")
        print("\nOr if you are in the terminal:")
        if sys.platform == "win32":
            print(f"{VENV_DIR}\\Scripts\\activate")
        else:
            print(f"source {VENV_DIR}/bin/activate")
        print("python main.py")
        
    except Exception as e:
        print(f"\nInstallation Failed: {e}")
        input("Press Enter to exit...")

if __name__ == "__main__":
    main()
