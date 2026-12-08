@echo off
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
cd /d "%~dp0"

echo ==============================================
echo   Actualizando el explorador del indice...
echo ==============================================
echo.

where py >nul 2>nul
if %errorlevel%==0 (
    py codigo\generar_explorador.py
) else (
    python codigo\generar_explorador.py
)

if errorlevel 1 (
    echo.
    echo Hubo un error. Revisa el mensaje de arriba.
    echo Si dice que no encuentra Python, numpy o pandas, instale el entorno con: pip install -r requirements.txt
    pause
    exit /b 1
)

echo.
echo Listo. Abriendo el explorador en el navegador...
start "" "explorador_indice_presion_maule.html"
timeout /t 3 >nul
