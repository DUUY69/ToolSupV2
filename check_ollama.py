"""
Check Ollama Setup - Simple version without emoji
"""
import sys
import subprocess
import json
from pathlib import Path

def check_ollama():
    print("=" * 60)
    print("Checking Ollama Setup")
    print("=" * 60)
    print()
    
    # Check Ollama installed
    print("1. Checking Ollama installation...")
    try:
        result = subprocess.run(["ollama", "--version"], capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            print(f"   OK: Ollama installed - {result.stdout.strip()}")
        else:
            print("   ERROR: Ollama not found")
            return False
    except FileNotFoundError:
        print("   ERROR: Ollama not installed")
        print("   Download from: https://ollama.com")
        return False
    except Exception as e:
        print(f"   ERROR: {e}")
        return False
    print()
    
    # Check models
    print("2. Checking downloaded models...")
    
    # Đọc model từ config.json
    model_name = "llama3"  # default
    base_dir = Path(__file__).parent.absolute()
    config_file = base_dir / "config.json"
    if config_file.exists():
        try:
            with open(config_file, "r", encoding="utf-8") as f:
                config = json.load(f)
                if config.get("model_provider") == "ollama":
                    model_name = config.get("llm_model", "llama3")
        except:
            pass
    
    try:
        result = subprocess.run(["ollama", "list"], capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            lines = result.stdout.strip().split('\n')
            if len(lines) > 1:
                models = [line.split()[0] for line in lines[1:] if line.strip()]
                if models:
                    print(f"   OK: Found {len(models)} model(s):")
                    for model in models:
                        print(f"      - {model}")
                    
                    # Kiểm tra model hiện tại
                    model_base = model_name.split(":")[0] if ":" in model_name else model_name
                    found = any(model_base.lower() in m.lower() or model_name.lower() in m.lower() for m in models)
                    if found:
                        print(f"   OK: Model {model_name} found")
                    else:
                        print(f"   WARNING: Model {model_name} not found")
                        print(f"   Run: ollama pull {model_name}")
                else:
                    print("   WARNING: No models downloaded")
                    print(f"   Run: ollama pull {model_name}")
            else:
                print("   WARNING: No models downloaded")
                print(f"   Run: ollama pull {model_name}")
        else:
            print("   WARNING: Cannot check models")
    except Exception as e:
        print(f"   ERROR: {e}")
    print()
    
    # Check langchain-ollama
    print("3. Checking langchain-ollama package...")
    try:
        import langchain_ollama
        print("   OK: langchain-ollama installed")
    except ImportError:
        print("   ERROR: langchain-ollama not installed")
        print("   Install: pip install langchain-ollama")
        return False
    print()
    
    # Check server
    print("4. Checking Ollama server...")
    try:
        import requests
        response = requests.get("http://localhost:11434/api/tags", timeout=2)
        if response.status_code == 200:
            print("   OK: Ollama server is running")
        else:
            print("   WARNING: Ollama server not responding")
    except ImportError:
        print("   SKIP: requests not installed (optional)")
    except Exception as e:
        print(f"   WARNING: Cannot connect to Ollama server: {e}")
        print("   Make sure Ollama service is running")
    print()
    
    print("=" * 60)
    print("Summary:")
    print("=" * 60)
    print("Ollama is ready to use!")
    print()
    print("To use Ollama in ToolSub_V2:")
    print("1. Edit config.json:")
    print('   "model_provider": "ollama"')
    print(f'   "llm_model": "{model_name}"')
    print()
    print("2. Run: python main.py")

if __name__ == "__main__":
    check_ollama()
