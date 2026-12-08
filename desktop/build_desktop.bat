@echo off
REM Builds IPECS.exe (the desktop app) on Windows. Run setup_windows.bat once before this.
REM Result: desktop\dist\IPECS\IPECS.exe  +  a shortcut "IPECS" on the Desktop.
setlocal
cd /d "%~dp0\.."
if not exist .venv\Scripts\activate.bat (
  echo Please run setup_windows.bat first ^(it creates the .venv folder^).
  pause & exit /b 1
)
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt -r desktop\requirements-desktop.txt || goto :err

echo.
echo Building IPECS.exe ^(takes 3-10 minutes the first time^)...
python -m PyInstaller --noconfirm --clean desktop\ipecs.spec --distpath desktop\dist --workpath desktop\build || goto :err

REM The app keeps its data in %LOCALAPPDATA%\IPECS. On the first build, bring over the data and keys you already use.
set "HOME_DIR=%LOCALAPPDATA%\IPECS"
if not exist "%HOME_DIR%\data" mkdir "%HOME_DIR%\data"
if not exist "%HOME_DIR%\receipts" mkdir "%HOME_DIR%\receipts"
if not exist "%HOME_DIR%\.env" if exist .env copy .env "%HOME_DIR%\.env" >nul && echo Copied .env to %HOME_DIR%
if not exist "%HOME_DIR%\data\ipecs.db" if exist data\ipecs.db (
  copy data\ipecs.db "%HOME_DIR%\data\ipecs.db" >nul
  xcopy receipts "%HOME_DIR%\receipts" /E /I /Y /Q >nul
  for %%F in (data\*.txt data\settings.json) do copy "%%F" "%HOME_DIR%\data\" >nul
  echo Copied your existing database and receipt images to %HOME_DIR%
)

powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\IPECS.lnk'); $s.TargetPath='%CD%\desktop\dist\IPECS\IPECS.exe'; $s.WorkingDirectory='%CD%\desktop\dist\IPECS'; $s.IconLocation='%CD%\desktop\dist\IPECS\IPECS.exe'; $s.Save()"

echo.
echo Done. Open IPECS from the shortcut on your Desktop, or desktop\dist\IPECS\IPECS.exe
echo Optional: install Inno Setup and open desktop\installer.iss to make IPECS_Setup.exe for other laptops.
pause
exit /b 0
:err
echo Build failed. Scroll up for the first red error line.
pause
exit /b 1
