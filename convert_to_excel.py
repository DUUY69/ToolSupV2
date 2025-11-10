"""
Script chuyển đổi CSV sang Excel cho ToolSub_V2
"""
# Fix encoding for Windows
import sys
import io
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import pandas as pd
from pathlib import Path

# Đường dẫn tệp CSV và thư mục đầu ra
BASE_DIR = Path(__file__).parent.absolute()
csv_file_path = BASE_DIR / "Folder_CSV" / "AI_Metadata.csv"
excel_output_path = BASE_DIR / "Folder_Excel" / "AI_Metadata.xlsx"

# Tạo thư mục nếu chưa có
excel_output_path.parent.mkdir(parents=True, exist_ok=True)

# Kiểm tra file CSV tồn tại
if not csv_file_path.exists():
    print(f"❌ Không tìm thấy file CSV: {csv_file_path}")
    print("   Vui lòng chạy main.py trước để tạo CSV")
    exit(1)

# Đọc dữ liệu từ tệp CSV
print(f"📄 Reading CSV: {csv_file_path}")
df = pd.read_csv(csv_file_path)

# Thay thế các giá trị trống bằng 'null'
df.fillna('null', inplace=True)

# Chọn các cột cụ thể để đảm bảo thứ tự
columns_order = [
    'No', 
    'Type', 
    'Name', 
    'Tag', 
    'KeyWord', 
    'Description', 
    'Year', 
    'Source Type', 
    'References', 
    'Note'
]

# Kiểm tra các cột có tồn tại không
missing_columns = [col for col in columns_order if col not in df.columns]
if missing_columns:
    print(f"⚠️ Warning: Missing columns: {missing_columns}")
    # Chỉ lấy các cột có sẵn
    columns_order = [col for col in columns_order if col in df.columns]

df = df[columns_order]

# Xuất dữ liệu ra tệp Excel
print(f"💾 Writing Excel: {excel_output_path}")
df.to_excel(excel_output_path, index=False, engine='openpyxl')

print(f"✅ Đã chuyển đổi thành công!")
print(f"   CSV: {csv_file_path}")
print(f"   Excel: {excel_output_path}")

