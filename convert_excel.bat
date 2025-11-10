@echo off
cd /d "%~dp0"
echo ========================================
echo ToolSub_V2 - Convert CSV to Excel
echo ========================================
echo.
python convert_to_excel.py
pause

