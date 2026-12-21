@echo off
setlocal
title Mini-Sumo 3D Lab v3.2 (Inicio desde codigo fuente)

echo === Mini-Sumo 3D Lab v3.2.0 ===
echo Recomendacion: usa Mini-Sumo-3D-Lab-Setup-v3.2.0.exe desde Releases para NO depender de Python.
echo.

set "PY_EXE="
if exist "%~dp0.venv\Scripts\python.exe" set "PY_EXE=%~dp0.venv\Scripts\python.exe"
if not defined PY_EXE (
  if exist "C:\Users\%USERNAME%\.gemini\antigravity\plugin_data\cad\venv\Scripts\python.exe" (
    set "PY_EXE=C:\Users\%USERNAME%\.gemini\antigravity\plugin_data\cad\venv\Scripts\python.exe"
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
  pause
  exit /b 1
)

echo [INFO] Verificando dependencias en: %PY_EXE%
"%PY_EXE%" -c "import mujoco, websockets, numpy"
if errorlevel 1 (
  echo [INFO] Instalando dependencias requeridas (salida visible)...
  "%PY_EXE%" -m pip install -r "%~dp0requirements.txt"
  if errorlevel 1 (
    echo [ERROR] Fallo pip install. Revisa tu conexion o usa el Setup .exe.
    pause
    exit /b 1
  )
)

echo [OK] Abriendo ventana nativa acelerada por GPU...
"%PY_EXE%" -u "%~dp0launcher.py"
if errorlevel 1 pause
