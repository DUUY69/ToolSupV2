"""
Script kiểm tra setup ToolSub_V2
Kiểm tra tất cả dependencies và cấu hình cần thiết
"""
import sys
import os
from pathlib import Path
import json

# Fix encoding for Windows
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

BASE_DIR = Path(__file__).parent.absolute()

def check_python_version():
    """Kiểm tra Python version"""
    print("1. Checking Python version...")
    version = sys.version_info
    if version.major >= 3 and version.minor >= 8:
        print(f"   [OK] Python {version.major}.{version.minor}.{version.micro} - OK")
        return True
    else:
        print(f"   [FAIL] Python {version.major}.{version.minor}.{version.micro} - Can Python 3.8+")
        return False

def check_package(package_name, import_name=None):
    """Kiểm tra package đã cài chưa"""
    if import_name is None:
        import_name = package_name
    
    try:
        __import__(import_name)
        return True
    except ImportError:
        return False

def check_dependencies():
    """Kiểm tra tất cả dependencies"""
    print("\n2. Checking dependencies...")
    
    required_packages = {
        "langchain": "langchain",
        "langchain-ollama": "langchain_ollama",
        "pandas": "pandas",
        "openpyxl": "openpyxl",
        "requests": "requests",
        "pymupdf": "fitz",
        "beautifulsoup4": "bs4"
    }
    
    missing = []
    installed = []
    
    for pkg_name, import_name in required_packages.items():
        if check_package(pkg_name, import_name):
            print(f"   [OK] {pkg_name} - OK")
            installed.append(pkg_name)
        else:
            print(f"   [MISSING] {pkg_name} - MISSING")
            missing.append(pkg_name)
    
    return missing, installed

def check_ollama():
    """Kiểm tra Ollama setup"""
    print("\n3. Checking Ollama...")
    
    # Kiểm tra Ollama command
    import subprocess
    try:
        result = subprocess.run(["ollama", "--version"], 
                              capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            print(f"   [OK] Ollama installed - {result.stdout.strip()}")
        else:
            print("   [FAIL] Ollama not found")
            return False
    except (FileNotFoundError, subprocess.TimeoutExpired):
        print("   [FAIL] Ollama not found - Can cai Ollama tu https://ollama.ai")
        return False
    
    # Đọc model từ config.json
    model_name = "llama3"  # default
    config_file = BASE_DIR / "config.json"
    if config_file.exists():
        try:
            with open(config_file, "r", encoding="utf-8") as f:
                config = json.load(f)
                if config.get("model_provider") == "ollama":
                    model_name = config.get("llm_model", "llama3")
        except:
            pass
    
    # Kiểm tra models
    try:
        result = subprocess.run(["ollama", "list"], 
                              capture_output=True, text=True, timeout=5)
        # Parse model name (có thể có tag như "qwen2.5:14b-instruct" hoặc chỉ "qwen2.5")
        model_base = model_name.split(":")[0] if ":" in model_name else model_name
        if model_base.lower() in result.stdout.lower() or model_name.lower() in result.stdout.lower():
            print(f"   [OK] Model {model_name} found")
            return True
        else:
            print(f"   [WARN] Model {model_name} not found - Chay: ollama pull {model_name}")
            return False
    except:
        print("   [WARN] Could not check models")
        return False

def check_folders():
    """Kiểm tra cấu trúc thư mục"""
    print("\n4. Checking folder structure...")
    
    required_folders = [
        "Folder_Download",
        "Folder_MD",
        "Folder_CSV",
        "Folder_Excel",
        "lib"
    ]
    
    all_ok = True
    for folder in required_folders:
        folder_path = BASE_DIR / folder
        if folder_path.exists():
            print(f"   [OK] {folder}/ - OK")
        else:
            print(f"   [WARN] {folder}/ - Missing (se tu dong tao khi chay)")
            all_ok = False
    
    return all_ok

def check_config():
    """Kiểm tra config.json"""
    print("\n5. Checking config.json...")
    
    config_file = BASE_DIR / "config.json"
    if not config_file.exists():
        print("   ❌ config.json not found")
        return False
    
    try:
        with open(config_file, "r", encoding="utf-8") as f:
            config = json.load(f)
        
        print(f"   [OK] config.json found")
        print(f"   [INFO] Model provider: {config.get('model_provider', 'N/A')}")
        print(f"   [INFO] LLM model: {config.get('llm_model', 'N/A')}")
        
        # Kiểm tra Ollama config
        if config.get("model_provider") == "ollama":
            if config.get("ollama_base_url"):
                print(f"   [OK] Ollama base URL: {config.get('ollama_base_url')}")
            else:
                print("   [WARN] Ollama base URL not set")
        
        return True
    except Exception as e:
        print(f"   [FAIL] Error reading config.json: {e}")
        return False

def check_lib_modules():
    """Kiểm tra lib modules"""
    print("\n6. Checking lib modules...")
    
    # Add lib to path
    import sys
    lib_dir = BASE_DIR / "lib"
    if str(lib_dir) not in sys.path:
        sys.path.insert(0, str(lib_dir))
    
    required_modules = [
        ("lib.config", "config"),
        ("lib.reference_analyzer", "reference_analyzer"),
        ("lib.rag_simple", "rag_simple"),
        ("lib.text_preprocessor", "text_preprocessor"),
        ("lib.caching", "caching"),
        ("lib.pdf_to_md", "pdf_to_md")
    ]
    
    missing = []
    for module_path, module_name in required_modules:
        try:
            # Try importing from lib directory
            if str(lib_dir) not in sys.path:
                sys.path.insert(0, str(lib_dir))
            __import__(module_name)
            print(f"   [OK] {module_path} - OK")
        except ImportError as e:
            # Try full path import
            try:
                __import__(module_path)
                print(f"   [OK] {module_path} - OK")
            except ImportError:
                print(f"   [FAIL] {module_path} - MISSING: {e}")
                missing.append(module_path)
    
    return len(missing) == 0

def main():
    """Chạy tất cả kiểm tra"""
    print("=" * 60)
    print("ToolSub_V2 - Setup Checker")
    print("=" * 60)
    
    results = {
        "python": check_python_version(),
        "dependencies": None,
        "ollama": check_ollama(),
        "folders": check_folders(),
        "config": check_config(),
        "lib_modules": check_lib_modules()
    }
    
    missing_packages, installed_packages = check_dependencies()
    results["dependencies"] = len(missing_packages) == 0
    
    # Tổng kết
    print("\n" + "=" * 60)
    print("Summary:")
    print("=" * 60)
    
    all_ok = True
    for check_name, result in results.items():
        if result:
            print(f"[OK] {check_name}: OK")
        else:
            print(f"[FAIL] {check_name}: FAILED")
            all_ok = False
    
    if missing_packages:
        print(f"\n[FAIL] Missing packages: {', '.join(missing_packages)}")
        print(f"\n[INFO] Cai dat thieu:")
        print(f"   pip install {' '.join(missing_packages)}")
        all_ok = False
    
    print("\n" + "=" * 60)
    if all_ok:
        print("[SUCCESS] Tat ca da san sang! Ban co the chay:")
        print("   python run_workflow.py")
    else:
        print("[WARN] Can cai dat them mot so packages")
        print("\n[INFO] Chay lenh sau de cai tat ca:")
        print("   pip install -r requirements.txt")
    print("=" * 60)
    return all_ok

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

