@echo off
setlocal enabledelayedexpansion
title Mini-Sumo 3D Lab v3 (MuJoCo + Three.js)

set "PORT=8765"
set "URL=http://127.0.0.1:%PORT%/?v=8"

netstat -ano | findstr ":%PORT% " | findstr "LISTENING" >nul
if %errorlevel%==0 (
  echo [OK] Servidor ya activo en puerto %PORT%. Abriendo navegador...
  start "" "%URL%"
  exit /b 0
)

REM 1. Preferir venv local del paquete portable si ya existe
set "PY_EXE="
if exist "%~dp0.venv\Scripts\python.exe" (
  set "PY_EXE=%~dp0.venv\Scripts\python.exe"
)

REM 2. Preferir venv CAD/MuJoCo si esta en la PC del autor
if not defined PY_EXE (
  if exist "C:\Users\%USERNAME%\.gemini\antigravity\plugin_data\cad\venv\Scripts\python.exe" (
    set "PY_EXE=C:\Users\%USERNAME%\.gemini\antigravity\plugin_data\cad\venv\Scripts\python.exe"
  )
)

REM 3. Buscar Python real instalado (omitiendo stub de Microsoft Store)
if not defined PY_EXE (
  if exist "%LOCALAPPDATA%\Python\bin\python.exe" (
    set "PY_EXE=%LOCALAPPDATA%\Python\bin\python.exe"
  )
)
if not defined PY_EXE (
  where py >nul 2>&1 && (
    py -3 -c "import sys; print(sys.executable)" > "%TEMP%\sumo_py.txt" 2>nul
    set /p PY_EXE=<"%TEMP%\sumo_py.txt"
    del "%TEMP%\sumo_py.txt" >nul 2>&1
  )
)
if not defined PY_EXE (
  for /f "delims=" %%I in ('where python 2^>nul') do (
    echo %%I | findstr /I "WindowsApps" >nul || (
      if not defined PY_EXE set "PY_EXE=%%I"
    )
  )
)

if not defined PY_EXE (
  echo [ERROR] No se encontro Python 3.10+.
  echo Instala Python desde https://www.python.org/downloads/ (marca "Add python.exe to PATH") y vuelve a abrir este archivo.
  pause
  exit /b 1
)

REM 4. Verificar si mujoco/websockets/numpy ya estan instalados; si no, crear .venv local
"%PY_EXE%" -c "import mujoco, websockets, numpy" >nul 2>&1
if not %errorlevel%==0 (
  echo [SETUP] Primera ejecucion: creando entorno .venv e instalando MuJoCo, websockets y numpy...
  "%PY_EXE%" -m venv "%~dp0.venv"
  if not %errorlevel%==0 (
    echo [ERROR] No se pudo crear el entorno virtual.
    pause
    exit /b 1
  )
  set "PY_EXE=%~dp0.venv\Scripts\python.exe"
  "%PY_EXE%" -m pip install --upgrade pip
  "%PY_EXE%" -m pip install -r "%~dp0requirements.txt"
  if not %errorlevel%==0 (
    echo [ERROR] Fallo la instalacion de dependencias.
    pause
    exit /b 1
  )
)

echo [OK] Usando Python: %PY_EXE%
echo [OK] Abriendo %URL% ...
start "" "%URL%"
"%PY_EXE%" -u "%~dp0server.py"
pause
