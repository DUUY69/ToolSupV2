"""Kiểm tra CSV xem có field nào null không"""
# Fix encoding for Windows
import sys
import io
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import pandas as pd
from pathlib import Path

csv_file = Path("Folder_CSV/AI_Metadata.csv")

if not csv_file.exists():
    print(f"[ERROR] Khong tim thay file: {csv_file}")
    exit(1)

df = pd.read_csv(csv_file)

print("=" * 60)
print("CSV Analysis")
print("=" * 60)
print(f"\nTotal rows: {len(df)}")
print(f"Total columns: {len(df.columns)}")

print("\n" + "=" * 60)
print("Checking for null/empty fields:")
print("=" * 60)

all_ok = True
for col in df.columns:
    null_count = df[col].isna().sum()
    empty_count = (df[col].astype(str).str.strip() == '').sum()
    total_empty = null_count + empty_count
    
    status = "[OK]" if total_empty == 0 else f"[{total_empty} EMPTY]"
    print(f"{col:20s}: {status} ({null_count} null, {empty_count} empty)")
    
    if total_empty > 0:
        all_ok = False

print("\n" + "=" * 60)
print("Latest row (most recent):")
print("=" * 60)
if len(df) > 0:
    latest = df.iloc[-1]
    for col in df.columns:
        value = latest[col]
        if pd.isna(value) or str(value).strip() == '':
            print(f"{col:20s}: [EMPTY]")
        else:
            val_str = str(value)
            if len(val_str) > 80:
                val_str = val_str[:77] + "..."
            print(f"{col:20s}: {val_str}")

print("\n" + "=" * 60)
if all_ok:
    print("[SUCCESS] All fields are filled!")
else:
    print("[WARNING] Some fields are empty/null")
print("=" * 60)

