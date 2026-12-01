@echo off
setlocal EnableDelayedExpansion
REM ==========================================================================
REM  Comparte "Comparar bases" por INTERNET usando un tunel gratuito de
REM  Cloudflare (Quick Tunnel). Genera un enlace https://xxxx.trycloudflare.com
REM
REM  - Tu computador debe quedar ENCENDIDO con esta ventana abierta.
REM  - Los documentos se procesan en TU computador (no en un servidor externo).
REM  - El enlace cambia cada vez que ejecutas este archivo.
REM  - Requisito (una sola vez):  winget install --id Cloudflare.cloudflared
REM ==========================================================================

cd /d "%~dp0"

REM --- Validacion 1: entorno virtual de Python ---------------------------------
if not exist "venv\Scripts\python.exe" (
    echo [AVISO] No se encontro el entorno virtual. Ejecuta primero "instalar.bat".
    pause
    exit /b 1
)

REM --- Validacion 2: programa cloudflared instalado ----------------------------
where cloudflared >nul 2>&1
if errorlevel 1 (
    echo [AVISO] No se encontro "cloudflared".
    echo Instalalo abriendo PowerShell y ejecutando:
    echo.
    echo     winget install --id Cloudflare.cloudflared
    echo.
    echo Luego cierra PowerShell y vuelve a abrir este archivo.
    pause
    exit /b 1
)

REM --- Pregunta: quien podra entrar? ------------------------------------------
echo ==========================================================
echo   Comparar bases - COMPARTIR POR INTERNET
echo ==========================================================
echo.
echo Escribe los correos que podran entrar, separados por espacio.
echo   Ejemplo:  ana@empresa.cl juan@gmail.com
echo   Para toda una empresa:  *@empresa.cl
echo Cada persona recibira un codigo en su correo para entrar.
echo.
echo Si solo presionas Enter (sin escribir nada), el enlace sera PUBLICO.
echo.
set "CORREOS="
set "PROTECCION="
set /p "CORREOS=Correos permitidos: "

REM Usamos saltos (goto) en vez de bloques con parentesis: dentro de
REM parentesis, las preguntas al usuario en .bat se comportan de forma rara.
if not defined CORREOS goto :sin_correos
goto :con_correos

:sin_correos
echo.
echo [ATENCION] Cualquier persona que tenga el enlace podra usar la app.
REM "choice" espera UNA tecla (S o N), sin necesidad de presionar Enter.
REM Devuelve errorlevel 1 si se presiona S y 2 si se presiona N.
choice /c SN /m "Continuar SIN proteccion por correo"
if errorlevel 2 goto :cancelado
goto :iniciar

:con_correos
REM Separamos los correos uno por uno. Usamos "for /f" sobre el texto porque
REM el "for" normal interpretaria "*@empresa.cl" como un nombre de archivo.
set "RESTO=%CORREOS%"
:siguiente_correo
set "ACTUAL="
for /f "tokens=1*" %%a in ("!RESTO!") do (
    set "ACTUAL=%%a"
    set "RESTO=%%b"
)
if defined ACTUAL set "PROTECCION=!PROTECCION! --allowed-mail !ACTUAL!"
if defined ACTUAL if defined RESTO goto :siguiente_correo
echo.
echo Acceso limitado a: %CORREOS%
goto :iniciar

:cancelado
echo.
echo Cancelado. No se compartio nada.
pause
exit /b 0

:iniciar
REM --- Iniciar la app SOLO en este equipo (127.0.0.1) ---------------------------
REM No hace falta abrirla a la red local: el tunel se conecta desde este mismo equipo.
set COMPARAR_HOST=127.0.0.1
set COMPARAR_PUERTO=5000
start "Comparar bases - servidor (no cerrar)" venv\Scripts\python.exe app.py

REM Esperamos 3 segundos para que el servidor alcance a arrancar
timeout /t 3 /nobreak >nul

echo.
echo ==========================================================
echo  Busca abajo una linea con  https://....trycloudflare.com
echo  Ese es el enlace que debes compartir.
echo  Para dejar de compartir: cierra esta ventana Y la ventana del servidor.
echo ==========================================================
echo.

REM --- Abrir el tunel ----------------------------------------------------------
cloudflared tunnel --url http://localhost:%COMPARAR_PUERTO% !PROTECCION!

if errorlevel 1 (
    echo.
    echo [ERROR] El tunel se detuvo. Si usaste correos, actualiza cloudflared con:
    echo     winget upgrade --id Cloudflare.cloudflared
    pause
)
endlocal
