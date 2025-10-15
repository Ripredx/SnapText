@echo off
echo SnapText derleme islemi basliyor...

REM Eski build dosyalarini temizle
echo Eski build dosyalari temizleniyor...
if exist "build" rmdir /s /q "build"
if exist "dist" rmdir /s /q "dist"
if exist "__pycache__" rmdir /s /q "__pycache__"
if exist "dist_obf" rmdir /s /q "dist_obf"
if exist "SnapText.spec" del /f /q "SnapText.spec"

REM Gerekli dosyalarin varligini kontrol et
if not exist "main.py" (
    echo HATA: main.py bulunamadi!
    pause
    exit /b 1
)

if not exist "logo-clear.ico" (
    echo HATA: logo-clear.ico bulunamadi!
    pause
    exit /b 1
)

if not exist "icons" (
    echo HATA: icons klasoru bulunamadi!
    pause
    exit /b 1
)

echo Derleme basliyor...
python -m PyInstaller --noconfirm --onefile --windowed --icon=logo-clear.ico --add-data "icons;icons/" --add-data "logo-clear.ico;." --add-data "logo-clear.png;." --name "SnapText" main.py

if errorlevel 1 (
    echo HATA: Derleme sirasinda bir hata olustu!
    pause
    exit /b 1
)

echo.
echo Derleme basariyla tamamlandi!
echo Cikti dosyasi: dist\SnapText.exe
echo.
pause 