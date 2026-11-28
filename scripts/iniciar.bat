@echo off
title AmTech Cleaner
cd /d "%~dp0"

where py >nul 2>nul
if %errorlevel%==0 (set PY=py) else (set PY=python)

echo.
echo [1/3] Instalando dependencias do Python...
%PY% -m pip install -r ..\requirements.txt
if errorlevel 1 goto erro

echo.
echo [2/3] Compilando a interface (frontend React)..
cd ..\frontend
if not exist node_modules call npm install
call npm run build
if errorlevel 1 goto erro
cd ..\scripts

echo.
echo [3/3] Iniciando o AmTech Cleaner...
echo Abrira em: http://127.0.0.1:5050
%PY% ..\server.py

goto fim

:erro
echo.
echo Algo deu errado. Copie a mensagem acima e envie para ajuda.
pause

:fim
pause
