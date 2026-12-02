@echo off
setlocal

set "PROJECT_ROOT=%~dp0"
set "VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"

if /i "%VSCMD_ARG_TGT_ARCH%"=="x64" goto :msvc_ready

if not defined VSINSTALLDIR (
    if exist "%VSWHERE%" (
        for /f "usebackq tokens=*" %%i in (`"%VSWHERE%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VSINSTALLDIR=%%i\"
    )
)

if not defined VSINSTALLDIR (
    echo Error: Visual Studio with the x64 C++ build tools was not found.
    echo Install the "Desktop development with C++" workload, or run this script from an x64 Developer Command Prompt.
    exit /b 1
)

if not "%VSINSTALLDIR:~-1%"=="\" set "VSINSTALLDIR=%VSINSTALLDIR%\"

set "VCVARS=%VSINSTALLDIR%VC\Auxiliary\Build\vcvars64.bat"
if exist "%VCVARS%" goto :call_vcvars64

set "VCVARS=%VSINSTALLDIR%VC\Auxiliary\Build\vcvarsall.bat"
if not exist "%VCVARS%" goto :missing_vcvars
call "%VCVARS%" x64
goto :vcvars_done

:call_vcvars64
call "%VCVARS%"

:vcvars_done
if errorlevel 1 (
    echo Error: Failed to initialize the x64 MSVC environment.
    exit /b 1
)
goto :msvc_ready

:missing_vcvars
echo Error: Could not find vcvars64.bat or vcvarsall.bat under "%VSINSTALLDIR%".
exit /b 1

:msvc_ready
if not defined VSCMD_ARG_TGT_ARCH (
    where cl >nul 2>nul
    if errorlevel 1 (
        echo Error: MSVC environment initialization did not provide cl.exe.
        exit /b 1
    )
)

cd /d "%PROJECT_ROOT%"
py -3 --version >nul 2>nul
if not errorlevel 1 goto :run_with_py

python --version >nul 2>nul
if not errorlevel 1 goto :run_with_python

echo Error: Python 3.12 or newer was not found. Install Python and make "py -3" or "python" available.
exit /b 1

:run_with_py
py -3 "%PROJECT_ROOT%Engine\Source\Programs\MagicBuilder\main.py" %*
exit /b %errorlevel%

:run_with_python
python "%PROJECT_ROOT%Engine\Source\Programs\MagicBuilder\main.py" %*
exit /b %errorlevel%
