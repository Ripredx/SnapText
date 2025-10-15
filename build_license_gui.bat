@echo off

echo SnapText Lisans Anahtarı Oluşturucu derleniyor...
python -m PyInstaller --noconfirm --onefile --windowed --icon=logo-clear.ico --add-data "logo-clear.png;." --add-data "logo-clear.ico;." --name "snaptext_license" license_generator_gui.py
echo Derleme tamamlandi!
pause 