@echo off
rem Writes only the web UI of TiTi Relay-8 1.1.0 (LittleFS): flash-web.bat COM5
if "%~1"=="" ( echo Usage: flash-web.bat COM5 [baud, default 921600; use 115200 if it fails] & exit /b 1 )
set BAUD=%~2
if "%BAUD%"=="" set BAUD=921600
cd /d "%~dp0"
esptool.exe --chip esp32 --port %1 --baud %BAUD% write-flash 0x3D0000 TiTiRelay8-1.1.0-littlefs.bin || goto :fail
echo.
echo Done: the web UI is updated. The board keeps its settings and its firmware.
exit /b 0
:fail
echo.
echo FLASHING FAILED. Check the port and hold BOOT while it connects if needed.
exit /b 1
