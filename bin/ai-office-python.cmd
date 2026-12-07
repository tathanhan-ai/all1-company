@echo off
setlocal
for %%I in ("%~dp0..") do set "ENGINE_ROOT=%%~fI"

if defined PYTHONPATH (
  set "PYTHONPATH=%ENGINE_ROOT%\src;%PYTHONPATH%"
) else (
  set "PYTHONPATH=%ENGINE_ROOT%\src"
)
if not defined PYTHONUTF8 set "PYTHONUTF8=1"

if exist "%ENGINE_ROOT%\.venv\Scripts\python.exe" (
  set "PY_CMD=%ENGINE_ROOT%\.venv\Scripts\python.exe"
  goto :run_py
)

if defined AI_OFFICE_HOME (
  if exist "%AI_OFFICE_HOME%\venv\Scripts\python.exe" (
    set "PY_CMD=%AI_OFFICE_HOME%\venv\Scripts\python.exe"
    goto :run_py
  )
)

rem VPS-07: ban cai moi o %USERPROFILE%\.ai-office: Claude Desktop ban MSIX ao hoa thu muc AppData
rem (thu muc moi tao tu doan chat nam o ...\Packages\Claude_*\LocalCache\Local), goc ho so thi khong.
if defined USERPROFILE (
  if exist "%USERPROFILE%\.ai-office\venv\Scripts\python.exe" (
    set "PY_CMD=%USERPROFILE%\.ai-office\venv\Scripts\python.exe"
    goto :run_py
  )
)

rem VPS-03: ban cai cu o AppData.
if defined USERPROFILE (
  if exist "%USERPROFILE%\AppData\Local\ai-office\venv\Scripts\python.exe" (
    set "PY_CMD=%USERPROFILE%\AppData\Local\ai-office\venv\Scripts\python.exe"
    goto :run_py
  )
)

if defined LOCALAPPDATA (
  if exist "%LOCALAPPDATA%\ai-office\venv\Scripts\python.exe" (
    set "PY_CMD=%LOCALAPPDATA%\ai-office\venv\Scripts\python.exe"
    goto :run_py
  )
)

if defined AI_OFFICE_PYTHON (
  if exist "%AI_OFFICE_PYTHON%" (
    set "PY_CMD=%AI_OFFICE_PYTHON%"
    goto :run_py
  )
  where "%AI_OFFICE_PYTHON%" >nul 2>nul
  if not errorlevel 1 (
    set "PY_CMD=%AI_OFFICE_PYTHON%"
    goto :run_py
  )
)

if defined ALL1_PYTHON (
  if exist "%ALL1_PYTHON%" (
    set "PY_CMD=%ALL1_PYTHON%"
    goto :run_py
  )
  where "%ALL1_PYTHON%" >nul 2>nul
  if not errorlevel 1 (
    set "PY_CMD=%ALL1_PYTHON%"
    goto :run_py
  )
)

where py >nul 2>nul
if not errorlevel 1 (
  py -3 -c "import sys" >nul 2>nul
  if not errorlevel 1 goto :run_py_3
)

where python >nul 2>nul
if not errorlevel 1 (
  python -c "import sys" >nul 2>nul
  if not errorlevel 1 goto :run_python
)

echo [ai-office] ERROR: No Python interpreter found (.venv\Scripts\python.exe, AI_OFFICE_PYTHON, ALL1_PYTHON, py -3, python). 1>&2
exit /b 1

:run_py
"%PY_CMD%" %*
exit /b %ERRORLEVEL%

:run_py_3
py -3 %*
exit /b %ERRORLEVEL%

:run_python
python %*
exit /b %ERRORLEVEL%
