@echo off
title Pixel Pals and Strange Planet
cd /d "%~dp0"
if not exist server.py goto unzip
py -3 -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>&1
if not errorlevel 1 (
  py -3 server.py --open
  goto done
)
python -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>&1
if not errorlevel 1 (
  python server.py --open
  goto done
)
echo.
echo   You need Python 3.9 or newer, which is free.
echo   Get it from https://www.python.org/downloads/ and install it,
echo   then double-click this file again.
goto done
:unzip
echo.
echo   Unzip the folder first: right-click the ZIP file and choose Extract All.
echo   Then open the new folder and double-click this file again.
:done
echo.
pause
