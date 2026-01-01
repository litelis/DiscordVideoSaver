import os
import sys
import subprocess
import venv
import json

# Configuration
VENV_DIR = ".venv"
REQUIREMENTS_FILE = "requirements.txt"
CONFIG_FILE = "config.json"
MODEL_REPO = "TheBloke/TinyLlama-1.1B-Chat-v1.0-GGUF"
MODEL_FILENAME = "tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf"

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
    
    # Install llama-cpp-python with prebuilt wheels to avoid "Microsoft Visual C++ 14.0 is required" error
    print("Installing llama-cpp-python (prebuilt wheel)...")
    try:
        subprocess.check_call([
            pip_executable, "install", "llama-cpp-python",
            "--extra-index-url", "https://abetlen.github.io/llama-cpp-python/whl/cpu",
            "--prefer-binary"
        ])
    except subprocess.CalledProcessError:
        print("\n\nWarning: Failed to install llama-cpp-python from prebuilt wheel.")
        print("Please manually install Visual Studio Build Tools C++ workload or check your python version.")
        raise
    print("Dependencies installed.")

def setup_config():
    print_step("Configuring Bot")
    
    config_data = {
        "DISCORD_TOKEN": "YOUR_TOKEN_HERE",
        "AUTHORIZED_USER_IDS": [],
        "PORT": 8080,
        "SERVE_HOST": "serveo.net",
        "MODEL_PATH": f"./models/{MODEL_FILENAME}"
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

def download_model():
    print_step("Checking AI Model")
    script_content = f"""
import os
from huggingface_hub import hf_hub_download

model_dir = "models"
if not os.path.exists(model_dir):
    os.makedirs(model_dir)

print("Downloading/Verifying {MODEL_FILENAME}...")
hf_hub_download(
    repo_id="{MODEL_REPO}",
    filename="{MODEL_FILENAME}",
    local_dir=model_dir,
    local_dir_use_symlinks=False
)
print("Model ready.")
"""
    temp_script = "download_model_temp.py"
    with open(temp_script, "w") as f:
        f.write(script_content)
    
    try:
        subprocess.check_call([get_venv_python(), temp_script])
    finally:
        if os.path.exists(temp_script):
            os.remove(temp_script)

def main():
    print("Starting Installation...")
    try:
        create_venv()
        install_dependencies()
        setup_config()
        try:
            download_model()
        except Exception as e:
            print(f"\nWarning: Model download failed: {e}")
            print(f"Please manually download the model to ./models/{MODEL_FILENAME}")
        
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
