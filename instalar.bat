@echo off
REM Cambiamos a la carpeta donde esta este archivo para evitar errores de ruta
cd /d "%~dp0"

echo ==========================================
echo   Instalador de "Comparar bases"
echo ==========================================
echo.

REM Verificamos que Python este instalado y disponible en el sistema
python --version > nul 2>&1
if errorlevel 1 (
    echo [ERROR] No se encontro Python en tu computador.
    echo Instala Python 3.11 o superior desde https://www.python.org/downloads/
    echo Recuerda marcar la casilla "Add Python to PATH" durante la instalacion.
    echo.
    pause
    exit /b 1
)

REM Creamos el entorno virtual (venv) solo si no existe todavia
if not exist "venv\Scripts\python.exe" (
    echo Creando entorno virtual...
    python -m venv venv
    if errorlevel 1 (
        echo [ERROR] No se pudo crear el entorno virtual.
        pause
        exit /b 1
    )
) else (
    echo El entorno virtual ya existe. Se reutilizara.
)

echo.
echo Instalando dependencias desde requirements.txt...
venv\Scripts\python.exe -m pip install --upgrade pip
venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo [ERROR] Fallo la instalacion de dependencias.
    pause
    exit /b 1
)

echo.
echo ==========================================
echo   Instalacion completada con exito.
echo   Ya puedes abrir la app con iniciar.bat
echo ==========================================
echo.
pause
