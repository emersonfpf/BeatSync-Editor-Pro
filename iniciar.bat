@echo off
setlocal
cd /d "%~dp0"
title BeatSync Editor - Auto Montage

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

echo ========================================================
echo        Iniciando BeatSync Editor (Interface Visual)
echo ========================================================
echo.

%PY_CMD% gui_app.py

if %errorlevel% neq 0 (
    echo.
    echo ========================================================
    echo [AVISO] A aplicacao encerrou com codigo de erro.
    echo ========================================================
    pause
)
