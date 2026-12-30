@echo off
rem Writes TiTi Input-8 1.1.0 to an ESP32 on the given port: flash.bat COM5
if "%~1"=="" ( echo Usage: flash.bat COM5 [baud, default 921600; use 115200 if it fails] & exit /b 1 )
set BAUD=%~2
if "%BAUD%"=="" set BAUD=921600
cd /d "%~dp0"
esptool.exe --chip esp32 --port %1 --baud %BAUD% erase-flash || goto :fail
esptool.exe --chip esp32 --port %1 --baud %BAUD% write-flash 0x0 TiTiInput8-1.1.0-full.bin || goto :fail
echo.
echo Done. Open the serial monitor at 115200 baud to see the start-up.
exit /b 0
:fail
echo.
echo FLASHING FAILED. Check the port and hold BOOT while it connects if needed.
exit /b 1
