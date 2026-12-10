@echo off
chcp 65001 >nul
cd /d "%~dp0"
title IA6 KORI - Interfaz
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY ( where python >nul 2>nul && set "PY=python" )
if not defined PY (
  echo No se encontro Python. Instalelo desde https://www.python.org/downloads/
  echo y marque la casilla "Add python.exe to PATH". Luego vuelva a abrir este archivo.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo Creando el entorno de Python...
  %PY% -m venv .venv
)
".venv\Scripts\python.exe" -c "import streamlit, sklearn, pandas, matplotlib, joblib" >nul 2>nul
if errorlevel 1 (
  echo Instalando librerias, tarda unos minutos. No cierre esta ventana...
  ".venv\Scripts\python.exe" -m pip install --upgrade pip
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 (
    echo.
    echo Fallo la instalacion. Revise su conexion a internet y vuelva a abrir este archivo.
    pause
    exit /b 1
  )
)
echo.
echo Abriendo la interfaz en el navegador. Para cerrarla, cierre esta ventana.
".venv\Scripts\python.exe" -m streamlit run app.py
pause
