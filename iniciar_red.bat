@echo off
REM ==========================================================================
REM  Inicia "Comparar bases" para que OTROS computadores de la MISMA red
REM  (misma oficina o mismo wifi) puedan usarla desde su navegador.
REM  Para usarla solo en este computador, usa "iniciar.bat" (mas seguro).
REM ==========================================================================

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

REM 0.0.0.0 = escuchar en todas las tarjetas de red (no solo en este equipo)
set COMPARAR_HOST=0.0.0.0
set COMPARAR_PUERTO=5000

echo ==========================================================
echo   Comparar bases - MODO RED LOCAL
echo ==========================================================
echo.
echo  En ESTE computador abre:   http://127.0.0.1:%COMPARAR_PUERTO%
echo.
echo  En el OTRO computador abre: http://[IP de este equipo]:%COMPARAR_PUERTO%
echo  Las IP de este equipo son (usa la de tu red, ej. 192.168.x.x):
echo.
REM Mostramos las direcciones IPv4 de este equipo
ipconfig | findstr /i "IPv4"
echo.
echo  Si Windows pregunta por el Firewall, marca "Redes privadas" y Permitir.
echo  Para cerrar la aplicacion, cierra esta ventana o presiona Ctrl+C.
echo ==========================================================
echo.

REM Abrimos el navegador en este equipo despues de 2 segundos
start "" cmd /c "timeout /t 2 /nobreak > nul && start http://127.0.0.1:%COMPARAR_PUERTO%"

REM Iniciamos el servidor Flask usando el Python del entorno virtual
venv\Scripts\python.exe app.py

if errorlevel 1 (
    echo.
    echo [ERROR] La aplicacion se detuvo con un error. Revisa registro.log.
    pause
)
