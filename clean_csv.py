"""Xóa các row có Description hoặc Year trống"""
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
original_count = len(df)

print(f"[INFO] Original rows: {original_count}")

# Xóa các row có Description hoặc Year trống
df = df[df['Description'].notna() & (df['Description'].astype(str).str.strip() != '')]
df = df[df['Year'].notna() & (df['Year'].astype(str).str.strip() != '')]

# Reset index và update No
df = df.reset_index(drop=True)
df['No'] = range(1, len(df) + 1)

removed_count = original_count - len(df)

if removed_count > 0:
    print(f"[INFO] Removed {removed_count} incomplete rows")
    df.to_csv(csv_file, index=False, encoding='utf-8-sig')
    print(f"[OK] CSV cleaned! Now has {len(df)} rows")
else:
    print("[INFO] No incomplete rows to remove")

