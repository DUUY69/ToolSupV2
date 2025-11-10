@echo off
chcp 65001 >nul
echo ============================================================
echo ToolSub_V2 - Process Downloads
echo ============================================================
echo.
echo Xử lý file từ Folder_Download:
echo   - PDF → Convert sang MD rồi chuyển vào Folder_MD
echo   - MD  → Chuyển trực tiếp vào Folder_MD
echo.
python process_downloads.py
pause

