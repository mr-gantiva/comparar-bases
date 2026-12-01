@echo off
REM Cambiamos a la carpeta donde esta este archivo
cd /d "%~dp0"

REM Verificamos que exista el entorno virtual antes de arrancar
if not exist "venv\Scripts\python.exe" (
    echo [AVISO] No se encontro el entorno virtual.
    echo Por favor ejecuta primero "instalar.bat" haciendo doble clic en el.
    echo.
    pause
    exit /b 1
)

echo Iniciando "Comparar bases" en http://127.0.0.1:5000 ...
echo Para cerrar la aplicacion, cierra esta ventana o presiona Ctrl+C.
echo.

REM Esperamos 2 segundos en segundo plano y abrimos el navegador automaticamente
start "" cmd /c "timeout /t 2 /nobreak > nul && start http://127.0.0.1:5000"

REM Iniciamos el servidor Flask usando el Python del entorno virtual
venv\Scripts\python.exe app.py

if errorlevel 1 (
    echo.
    echo [ERROR] La aplicacion se detuvo con un error. Revisa registro.log.
    pause
)
