"""
Process Downloads - Chuyển file từ Folder_Download sang Folder_MD
- PDF → Convert sang MD rồi chuyển
- MD → Chuyển trực tiếp
"""
import os
import shutil
from pathlib import Path
from typing import List, Tuple
import sys

# Add lib to path
current_dir = Path(__file__).parent.absolute()
lib_dir = current_dir / "lib"
if str(lib_dir) not in sys.path:
    sys.path.insert(0, str(lib_dir))

from pdf_to_md import convert_pdf_to_md

# ==================== CẤU HÌNH ====================
BASE_DIR = Path(__file__).parent.absolute()
DOWNLOAD_DIR = BASE_DIR / "Folder_Download"
MD_DIR = BASE_DIR / "Folder_MD"

# Tạo thư mục nếu chưa có
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
MD_DIR.mkdir(parents=True, exist_ok=True)

def process_downloads():
    """
    Xử lý tất cả file trong Folder_Download:
    - PDF → Convert sang MD rồi chuyển sang Folder_MD
    - MD → Chuyển trực tiếp sang Folder_MD
    """
    print("=" * 60)
    print("📥 Processing Downloads → Folder_MD")
    print("=" * 60)
    
    # Kiểm tra Folder_Download có file không
    if not DOWNLOAD_DIR.exists():
        print(f"❌ Thư mục {DOWNLOAD_DIR} không tồn tại!")
        return
    
    # Tìm tất cả file PDF và MD
    pdf_files = list(DOWNLOAD_DIR.glob("*.pdf"))
    md_files = list(DOWNLOAD_DIR.glob("*.md"))
    
    total_files = len(pdf_files) + len(md_files)
    
    if total_files == 0:
        print(f"📂 Không tìm thấy file PDF hoặc MD trong {DOWNLOAD_DIR}")
        print(f"💡 Đặt file PDF hoặc MD vào {DOWNLOAD_DIR} và chạy lại script này")
        return
    
    print(f"\n📊 Tìm thấy:")
    print(f"   - {len(pdf_files)} file PDF")
    print(f"   - {len(md_files)} file MD")
    print(f"   - Tổng: {total_files} files\n")
    
    converted_count = 0
    moved_count = 0
    error_count = 0
    
    # Xử lý PDF files
    for pdf_file in pdf_files:
        try:
            print(f"\n📄 Processing PDF: {pdf_file.name}")
            
            # Convert PDF → MD
            md_output = MD_DIR / pdf_file.with_suffix('.md').name
            
            # Kiểm tra file đã tồn tại chưa
            if md_output.exists():
                print(f"⚠️  File {md_output.name} đã tồn tại, bỏ qua...")
                continue
            
            # Convert
            converted_md = convert_pdf_to_md(pdf_file, md_output)
            converted_count += 1
            
            print(f"✅ Converted: {pdf_file.name} → {converted_md.name}")
            
        except Exception as e:
            print(f"❌ Error processing {pdf_file.name}: {e}")
            error_count += 1
    
    # Xử lý MD files (chuyển trực tiếp)
    for md_file in md_files:
        try:
            print(f"\n📝 Processing MD: {md_file.name}")
            
            md_dest = MD_DIR / md_file.name
            
            # Kiểm tra file đã tồn tại chưa
            if md_dest.exists():
                print(f"⚠️  File {md_dest.name} đã tồn tại, bỏ qua...")
                continue
            
            # Move file
            shutil.move(str(md_file), str(md_dest))
            moved_count += 1
            
            print(f"✅ Moved: {md_file.name} → Folder_MD/")
            
        except Exception as e:
            print(f"❌ Error moving {md_file.name}: {e}")
            error_count += 1
    
    # Tổng kết
    print("\n" + "=" * 60)
    print("🎯 Hoàn tất!")
    print("=" * 60)
    print(f"✅ Converted PDF → MD: {converted_count} files")
    print(f"✅ Moved MD files: {moved_count} files")
    if error_count > 0:
        print(f"⚠️  Errors: {error_count} files")
    print(f"\n📂 Files đã được chuyển vào: {MD_DIR}")
    print(f"💡 Bây giờ bạn có thể chạy: python main.py")

def move_all_to_md():
    """
    Alias function để dễ gọi từ script khác
    """
    process_downloads()

if __name__ == "__main__":
    process_downloads()

