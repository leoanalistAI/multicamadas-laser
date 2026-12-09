@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title Multicamadas

where py >nul 2>nul
if %errorlevel%==0 (set "PY=py -3") else (set "PY=python")
%PY% --version >nul 2>nul
if errorlevel 1 (
  echo.
  echo  Python nao encontrado. Instale o Python 3.10 ou mais novo em
  echo  https://www.python.org/downloads/ marcando "Add python.exe to PATH".
  echo.
  pause
  exit /b 1
)

set "VPY=.venv\Scripts\python.exe"
if not exist "%VPY%" (
  echo [1/3] Criando o ambiente em .venv ...
  %PY% -m venv .venv
  if errorlevel 1 goto erro
)

if not exist ".venv\deps_ok.txt" (
  echo [2/3] Instalando dependencias. So na primeira vez, leva alguns minutos ...
  "%VPY%" -m pip install --upgrade pip -q
  "%VPY%" -m pip install -r requirements.txt
  if errorlevel 1 goto erro
  echo [3/3] Instalando o modo IA. E o download grande, pode demorar ...
  "%VPY%" -m pip install -r requirements-ia.txt
  if errorlevel 1 (
    echo.
    echo  AVISO: o modo IA nao foi instalado. O app abre so com o modo tom.
    echo  Para tentar de novo: .venv\Scripts\python -m pip install -r requirements-ia.txt
    echo.
  )
  echo ok> ".venv\deps_ok.txt"
)

"%VPY%" -m backend.main %*
if errorlevel 1 goto erro
exit /b 0

:erro
echo.
echo  Algo deu errado. Veja a mensagem acima.
echo  Para reinstalar do zero, apague a pasta .venv e rode o start.bat de novo.
echo.
pause
exit /b 1
