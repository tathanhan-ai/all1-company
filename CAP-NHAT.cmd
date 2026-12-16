@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul

set "SCRIPT=%~dp0deploy\windows-vps\cap-nhat-nhanh.ps1"
if not exist "%SCRIPT%" (
  echo [LOI] Khong tim thay "%SCRIPT%". Hay giai nen ca goi .zip roi chay lai.
  if not "%AI_OFFICE_NO_PAUSE%"=="1" pause
  exit /b 1
)

set "ARG1=%~1"
if not defined ARG1 goto :chay
if "%ARG1:~0,1%"=="-" goto :chay_tham_so

rem The folder of this file is replaced during the update: leave it and keep each run on one line with its exit.
cd /d "%SystemRoot%" & powershell -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%" -Goi "%~f1" && exit /b 0 || exit /b 1

:chay_tham_so
cd /d "%SystemRoot%" & powershell -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%" %* && exit /b 0 || exit /b 1

:chay
cd /d "%SystemRoot%" & powershell -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%" && exit /b 0 || exit /b 1
