@echo off
echo ========================================
echo Downloading Ollama Model
echo ========================================
echo.
echo Choose a model to download:
echo   1. llama3 (Recommended - 4.7GB)
echo   2. mistral (Fast - 4.1GB)
echo   3. gemma:7b (Google - 5.2GB)
echo   4. phi3:mini (Small - 2.3GB)
echo.
set /p choice="Enter choice (1-4): "

if "%choice%"=="1" (
    echo Downloading llama3...
    ollama pull llama3
) else if "%choice%"=="2" (
    echo Downloading mistral...
    ollama pull mistral
) else if "%choice%"=="3" (
    echo Downloading gemma:7b...
    ollama pull gemma:7b
) else if "%choice%"=="4" (
    echo Downloading phi3:mini...
    ollama pull phi3:mini
) else (
    echo Invalid choice. Downloading llama3 (default)...
    ollama pull llama3
)

echo.
echo Done! Check models with: ollama list
pause

