@echo off
echo SnapText Lisans Oluşturucu
echo =========================
echo.
echo 1. GUI Sürümü (Grafik Arayüz)
echo 2. Konsol Sürümü (Komut Satırı)
echo.
choice /c 12 /m "Hangi sürümü çalıştırmak istiyorsunuz"
if errorlevel 2 goto console
if errorlevel 1 goto gui

:gui
echo GUI sürümü başlatılıyor...
start "" ".\dist\snaptext_license_new.exe"
goto end

:console
echo Konsol sürümü başlatılıyor...
".\dist\snaptext_license_console.exe"
goto end

:end
echo.
pause

