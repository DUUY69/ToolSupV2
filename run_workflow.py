"""
Workflow script tổng hợp cho ToolSub_V2
Tự động chạy: MD → CSV → Excel
"""
import sys
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).parent.absolute()

def run_script(script_name, description):
    """Chạy một Python script"""
    script_path = BASE_DIR / script_name
    if not script_path.exists():
        print(f"❌ Không tìm thấy script: {script_name}")
        return False
    
    print(f"\n{'='*60}")
    print(f"🚀 {description}")
    print(f"{'='*60}")
    
    try:
        result = subprocess.run(
            [sys.executable, str(script_path)],
            cwd=str(BASE_DIR),
            check=True
        )
        print(f"✅ Hoàn thành: {description}\n")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Lỗi khi chạy {script_name}: {e}")
        return False
    except KeyboardInterrupt:
        print(f"\n⚠️ Đã dừng bởi người dùng")
        return False

def main():
    """Chạy workflow tổng hợp"""
    print("=" * 60)
    print("ToolSub_V2 - Complete Workflow")
    print("=" * 60)
    print("\nWorkflow sẽ thực hiện:")
    print("  🔍  Kiểm tra môi trường (dependency, config, Ollama, v.v.)")
    print("  0️⃣  Xử lý downloads (PDF → MD, chuyển vào Folder_MD)")
    print("  1️⃣  Xử lý MD files từ Folder_MD")
    print("     → Trích xuất metadata với AI")
    print("     → Xuất ra CSV")
    print("  2️⃣  Chuyển đổi CSV → Excel")
    print("\nBắt đầu...\n")

    # Bước tiền kiểm: chạy check_setup.py
    if not run_script("check_setup.py", "Bước kiểm tra môi trường (check_setup)"):
        print("\n❌ Dừng workflow do môi trường chưa sẵn sàng. Vui lòng khắc phục theo hướng dẫn ở trên.")
        return
    
    # Bước 0: Xử lý downloads (optional - chỉ chạy nếu có file)
    from pathlib import Path
    download_dir = BASE_DIR / "Folder_Download"
    if download_dir.exists():
        pdf_files = list(download_dir.glob("*.pdf"))
        md_files = list(download_dir.glob("*.md"))
        if pdf_files or md_files:
            print("📥 Tìm thấy file trong Folder_Download, xử lý trước...")
            run_script("process_downloads.py", "Bước 0: Xử lý Downloads")
    
    # Bước 1: Xử lý MD và tạo CSV
    success = run_script("main.py", "Bước 1: Xử lý MD và tạo CSV")
    
    if not success:
        print("\n❌ Dừng workflow do lỗi ở bước xử lý MD")
        return
    
    # Bước 2: Chuyển CSV sang Excel
    success = run_script("convert_to_excel.py", "Bước 2: Chuyển CSV sang Excel")
    
    if not success:
        print("\n⚠️ CSV đã được tạo nhưng không thể chuyển sang Excel")
        print("   Bạn có thể mở CSV trực tiếp bằng Excel")
        return
    
    print("\n" + "=" * 60)
    print("🎉 Hoàn tất workflow!")
    print("=" * 60)
    print(f"\n📄 CSV: {BASE_DIR / 'Folder_CSV' / 'AI_Metadata.csv'}")
    print(f"📊 Excel: {BASE_DIR / 'Folder_Excel' / 'AI_Metadata.xlsx'}")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️ Đã dừng workflow bởi người dùng")

