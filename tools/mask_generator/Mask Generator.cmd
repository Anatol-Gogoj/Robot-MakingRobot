@echo off
rem Starts the mask generator with the Python that comes with FreeCAD (issue 565). README.md is the guide.
setlocal
set "FcPython="
for /d %%d in ("%ProgramFiles%\FreeCAD*" "%LOCALAPPDATA%\Programs\FreeCAD*") do if exist "%%~d\bin\python.exe" set "FcPython=%%~d\bin\python.exe"
if not defined FcPython (
  echo FreeCAD was not found on this PC. Install FreeCAD 1.1, then start this again.
  pause
  exit /b 2
)
"%FcPython%" "%~dp0mask_generator.py" %*
if errorlevel 2 pause
