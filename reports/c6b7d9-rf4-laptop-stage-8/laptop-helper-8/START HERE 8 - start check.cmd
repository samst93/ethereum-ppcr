@echo off
title PPCR RF4 - stage 8, the client start check
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0rf4_helper_8\start_check.ps1"
if %errorlevel% equ 0 goto :eof
if %errorlevel% geq 20 goto :eof
echo.
echo The helper could not start. Take a picture of this window for Claude.
pause
