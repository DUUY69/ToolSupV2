"""Clear cache để test lại"""
# Fix encoding for Windows
import sys
import io
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import shutil
from pathlib import Path

cache_dir = Path(".cache/toolsub_v2")

if cache_dir.exists():
    print(f"[DELETE] Deleting cache directory: {cache_dir}")
    shutil.rmtree(cache_dir)
    print("[OK] Cache cleared successfully!")
else:
    print("[INFO] No cache directory found. Nothing to clear.")

print("\n[INFO] Bây giờ bạn có thể chạy lại workflow để test với cache mới.")

