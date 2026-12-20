@echo off
rem Writes only the firmware of TiTi Input-8 1.1.0: flash-firmware.bat COM5
if "%~1"=="" ( echo Usage: flash-firmware.bat COM5 [baud, default 921600; use 115200 if it fails] & exit /b 1 )
set BAUD=%~2
if "%BAUD%"=="" set BAUD=921600
cd /d "%~dp0"
esptool.exe --chip esp32 --port %1 --baud %BAUD% erase-region 0xe000 0x2000 || goto :fail
esptool.exe --chip esp32 --port %1 --baud %BAUD% write-flash 0x10000 TiTiInput8-1.1.0-ota.bin || goto :fail
echo.
echo Done: the firmware is updated. The board keeps its settings and its web UI.
exit /b 0
:fail
echo.
echo FLASHING FAILED. Check the port and hold BOOT while it connects if needed.
exit /b 1
