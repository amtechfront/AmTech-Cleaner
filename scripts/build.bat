@echo off
title Gerando AmTechCleaner.exe
cd /d "%~dp0"

where py >nul 2>nul
if %errorlevel%==0 (set PY=py) else (set PY=python)

echo.
echo [1/4] Instalando dependencias do Python...
%PY% -m pip install -r ..\requirements.txt
if errorlevel 1 goto erro

echo.
echo [2/4] Compilando a interface (frontend React)..
cd ..\frontend
call npm install
if errorlevel 1 goto erro
call npm run build
if errorlevel 1 goto erro
cd ..\scripts

echo.
echo [3/4] Gerando o executavel com PyInstaller...
%PY% -m PyInstaller --noconfirm --clean config\AmTechCleaner.spec
if errorlevel 1 goto erro

echo.
echo [4/4] Verificando saida...
if exist "%~dp0dist\AmTechCleaner.exe" (
    echo Pronto! O arquivo esta em: %~dp0dist\AmTechCleaner.exe
) else (
    echo AVISO: executavel nao encontrado na pasta dist.
)

pause
exit /b 0

:erro
echo.
echo Algo deu errado. Copie a mensagem acima e envie para ajuda.
pause
exit /b 1
