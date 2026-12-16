@echo off
chcp 65001 >nul
setlocal EnableExtensions
title Veeam ONE Neural AI Command Center (Port 8099)
cd /d "%~dp0"
echo ======================================================================
echo      VEEAM ONE NEURAL AI COMMAND CENTER BASLATILIYOR - PORT 8099
echo ======================================================================
echo.

set "PY_VER=3.11.9"
set "PY_URL=https://www.python.org/ftp/python/%PY_VER%/python-%PY_VER%-amd64.exe"
set "PY_SETUP=%TEMP%\python-%PY_VER%-amd64.exe"
set "PYBASE="

:: ---------------------------------------------------------------------
:: 1) Sistemde calisan bir Python var mi?
:: ---------------------------------------------------------------------
:find_python
set "PYBASE="
python -c "import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)" >nul 2>&1 && set "PYBASE=python"
if defined PYBASE goto python_ok

py -3 -c "import sys" >nul 2>&1 && set "PYBASE=py -3"
if defined PYBASE goto python_ok

for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do (
    if exist "%%~fD\python.exe" set "PYBASE="%%~fD\python.exe""
)
if defined PYBASE goto python_ok

for /d %%D in ("%ProgramFiles%\Python3*") do (
    if exist "%%~fD\python.exe" set "PYBASE="%%~fD\python.exe""
)
if defined PYBASE goto python_ok

if defined PY_INSTALL_TRIED goto python_fail
goto install_python

:: ---------------------------------------------------------------------
:: 2) Python yoksa internetten indir ve sessizce kur - yonetici gerekmez
:: ---------------------------------------------------------------------
:install_python
set "PY_INSTALL_TRIED=1"
echo [BILGI] Sistemde Python bulunamadi.
echo [BILGI] Python %PY_VER% internetten indiriliyor, lutfen bekleyin...
echo         %PY_URL%
echo.

if exist "%PY_SETUP%" del /f /q "%PY_SETUP%" >nul 2>&1

powershell -NoProfile -ExecutionPolicy Bypass -Command "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; $ProgressPreference = 'SilentlyContinue'; Invoke-WebRequest -Uri '%PY_URL%' -OutFile '%PY_SETUP%' -UseBasicParsing"

if not exist "%PY_SETUP%" (
    echo [BILGI] PowerShell ile indirilemedi, curl deneniyor...
    curl -L --fail -o "%PY_SETUP%" "%PY_URL%"
)

if not exist "%PY_SETUP%" goto download_fail

echo [BILGI] Python sessiz modda kuruluyor, bu islem 1-3 dakika surebilir...
"%PY_SETUP%" /quiet InstallAllUsers=0 PrependPath=1 Include_pip=1 Include_launcher=1 Include_test=0 SimpleInstall=1

del /f /q "%PY_SETUP%" >nul 2>&1

:: Yeni kurulan Python'u bu oturumda PATH'e ekle
set "PATH=%LOCALAPPDATA%\Programs\Python\Python311;%LOCALAPPDATA%\Programs\Python\Python311\Scripts;%PATH%"
echo [TAMAM] Python kurulumu tamamlandi.
echo.
goto find_python

:download_fail
echo.
echo [HATA] Python indirilemedi. Internet baglantisini veya proxy ayarlarini kontrol edin.
echo        Manuel kurulum icin: https://www.python.org/downloads/
echo        Kurulumda "Add python.exe to PATH" secenegini isaretleyin.
pause
exit /b 1

:python_fail
echo.
echo [HATA] Python kuruldu ancak bulunamadi. Bilgisayari yeniden baslatip tekrar deneyin.
pause
exit /b 1

:: ---------------------------------------------------------------------
:: 3) Gerekli kutuphaneler - fastapi / uvicorn
:: ---------------------------------------------------------------------
:python_ok
echo [BILGI] Python bulundu: %PYBASE%
set "PY_CMD="

if exist "venv\Scripts\python.exe" (
    venv\Scripts\python.exe -c "import fastapi, uvicorn" >nul 2>&1 && set "PY_CMD=venv\Scripts\python.exe"
)
if defined PY_CMD goto run_server

%PYBASE% -c "import fastapi, uvicorn" >nul 2>&1 && set "PY_CMD=%PYBASE%"
if defined PY_CMD goto run_server

echo [BILGI] Ilk kurulum: gerekli kutuphaneler yukleniyor...
if not exist "venv\Scripts\python.exe" %PYBASE% -m venv venv

if exist "venv\Scripts\python.exe" (
    venv\Scripts\python.exe -m pip install --upgrade pip >nul 2>&1
    venv\Scripts\python.exe -m pip install -r requirements.txt
    venv\Scripts\python.exe -c "import fastapi, uvicorn" >nul 2>&1 && set "PY_CMD=venv\Scripts\python.exe"
)
if defined PY_CMD goto run_server

echo [BILGI] Sanal ortam kurulamadi, kullanici profiline kuruluyor...
%PYBASE% -m pip install --user -r requirements.txt
%PYBASE% -c "import fastapi, uvicorn" >nul 2>&1 && set "PY_CMD=%PYBASE%"
if defined PY_CMD goto run_server

echo.
echo [HATA] Gerekli kutuphaneler kurulamadi. Internet / proxy baglantisini kontrol edin.
pause
exit /b 1

:: ---------------------------------------------------------------------
:: 4) Sunucuyu baslat
:: ---------------------------------------------------------------------
:run_server
echo [BILGI] Kullanilan Python: %PY_CMD%
echo [BILGI] Sunucu baslatiliyor, tarayici acilacak: http://127.0.0.1:8099
echo [BILGI] Kapatmak icin bu pencereyi kapatin veya durdur.bat calistirin.
echo.

start "" /min cmd /c "timeout /t 3 /nobreak >nul && start http://127.0.0.1:8099"
%PY_CMD% -m uvicorn server:app --host 0.0.0.0 --port 8099

echo.
echo [BILGI] Sunucu durduruldu.
pause
endlocal
