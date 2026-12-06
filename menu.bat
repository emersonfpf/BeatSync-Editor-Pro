@echo off
setlocal EnableDelayedExpansion
cd /d "%~dp0"
title BeatSync Editor - Menu

where py >nul 2>nul
if %errorlevel% equ 0 (
    set "PY_CMD=py -3"
) else (
    where python >nul 2>nul
    if %errorlevel% equ 0 (
        set "PY_CMD=python"
    ) else (
        echo ========================================================
        echo [ERRO] Python 3 nao foi encontrado no sistema!
        echo Instale o Python 3 em https://www.python.org/downloads/
        echo ========================================================
        pause
        exit /b 1
    )
)

:menu
cls
echo ====================================================================
echo                BEATSYNC EDITOR - MENU PRINCIPAL
echo ====================================================================
echo.
echo Escolha uma opcao:
echo.
echo   [1] Abrir Interface Visual (Recomendado)
echo   [2] Executar Demonstracao Rapida de Teste (sample_demo.py)
echo   [3] Instalar / Atualizar Dependencias (requirements.txt)
echo   [4] Sair
echo.
echo ====================================================================
set /p opt="Digite o numero da opcao e pressione Enter: "

if "%opt%"=="1" goto start_gui
if "%opt%"=="2" goto start_demo
if "%opt%"=="3" goto install_req
if "%opt%"=="4" goto exit_app

echo.
echo Opcao invalida!
pause
goto menu

:start_gui
echo.
echo Abrindo Interface Visual...
%PY_CMD% gui_app.py
pause
goto menu

:start_demo
echo.
echo Executando Demonstracao...
%PY_CMD% sample_demo.py
echo.
pause
goto menu

:install_req
echo.
echo Instalando dependencias...
%PY_CMD% -m pip install -r requirements.txt
echo.
pause
goto menu

:exit_app
exit /b 0
