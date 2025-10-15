#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import base64
import zlib
import marshal
import py_compile
import os
import shutil
import re

def fix_imports(source_code):
    """Relative import'ları absolute import'lara çevirir"""
    # from .hardware_id import -> from utils.hardware_id import
    source_code = re.sub(r'from \.(\w+) import', r'from utils.\1 import', source_code)
    # from . import -> from utils import  
    source_code = re.sub(r'from \. import', r'from utils import', source_code)
    return source_code

def obfuscate_file(input_file, output_file, class_mappings=None):
    """Gelişmiş kod karıştırma işlemi"""
    print(f"Obfuscating {input_file}...")
    
    if class_mappings is None:
        class_mappings = {}
    
    # Dosyayı oku
    with open(input_file, 'r', encoding='utf-8') as f:
        source_code = f.read()
    
    # Import'ları düzelt
    source_code = fix_imports(source_code)
    
    # Variable ve function isimlerini değiştir
    replacements = {
        'SnapTextApp': '_A1B2C3D4E5F6',
        'LicenseDialog': '_G7H8I9J0K1L2',
        'LicenseRenewalDialog': '_M3N4O5P6Q7R8',
        'OverlaySelector': '_S9T0U1V2W3X4',
        'initialize_app': '_Y5Z6A7B8C9D0',
        'show_license_dialog': '_E1F2G3H4I5J6',
        'check_license_on_startup': '_K7L8M9N0O1P2',
        'show_license_renewal_dialog': '_Q3R4S5T6U7V8',
        'take_screenshot_and_ocr': '_W9X0Y1Z2A3B4',
        'LicenseManager': '_Y3Z4A5B6C7D8',
        'HardwareID': '_C5D6E7F8G9H0'
    }
    
    # Class ve function isimlerini değiştir
    for old_name, new_name in replacements.items():
        # Class tanımları
        source_code = re.sub(rf'\bclass {old_name}\b', f'class {new_name}', source_code)
        # Function tanımları
        source_code = re.sub(rf'\bdef {old_name}\b', f'def {new_name}', source_code)
        # Function çağrıları ve referanslar
        source_code = re.sub(rf'\b{old_name}\b', new_name, source_code)
        
        # Class mappings'e ekle
        class_mappings[old_name] = new_name
    
    # String'leri encode et (basit)
    strings_to_encode = [
        'SnapText',
        'Lisans Yöneticisi',
        'Ayarlar',
        'Hakkında',
        'Çıkış'
    ]
    
    for string_val in strings_to_encode:
        if string_val in source_code:
            encoded = base64.b64encode(string_val.encode()).decode()
            source_code = source_code.replace(f'"{string_val}"', f'base64.b64decode("{encoded}").decode()')
            source_code = source_code.replace(f"'{string_val}'", f'base64.b64decode("{encoded}").decode()')
    
    # Base64 import'unu ekle
    if 'base64.b64decode' in source_code and 'import base64' not in source_code:
        source_code = 'import base64\n' + source_code
    
    # Final code'u encode et
    encoded_source = base64.b64encode(source_code.encode()).decode()
    
    # Wrapper code oluştur
    wrapper_code = f'''#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import base64
exec(compile(base64.b64decode('{encoded_source}').decode(), '{input_file}', 'exec'))
'''
    
    # Output dosyasını yaz
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(wrapper_code)
    
    return class_mappings

def obfuscate_utils_file(input_file, output_file, class_name, mappings):
    """Utils dosyalarını karıştır"""
    print(f"Obfuscating utils file: {input_file}")
    
    with open(input_file, 'r', encoding='utf-8') as f:
        source_code = f.read()
    
    # Class ismini değiştir
    if class_name in mappings:
        pattern = r'\bclass\s+' + re.escape(class_name) + r'\b'
        source_code = re.sub(pattern, f'class {mappings[class_name]}', source_code)
        
        # Diğer referansları da değiştir
        pattern = r'\b' + re.escape(class_name) + r'\b'
        source_code = re.sub(pattern, mappings[class_name], source_code)
    
    # Çıktı dosyasını yaz
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(f"# Obfuscated with Simple Python Obfuscator\n")
        f.write(f"# Original file: {input_file}\n")
        f.write(f"import base64\n")
        f.write(f"exec(compile(base64.b64decode({base64.b64encode(source_code.encode()).decode()!r}).decode(), '{input_file}', 'exec'))\n")
    
    print(f"Utils obfuscation complete: {output_file}")

def main():
    """Ana obfuscation işlemi"""
    print("SnapText Kod Karıştırıcı Başlatılıyor...")
    
    # Output klasörünü temizle ve oluştur
    output_dir = "dist_obf"
    if os.path.exists(output_dir):
        shutil.rmtree(output_dir)
    os.makedirs(output_dir, exist_ok=True)
    
    # Gerekli klasörleri kopyala
    folders_to_copy = ['utils', 'icons']
    for folder in folders_to_copy:
        if os.path.exists(folder):
            shutil.copytree(folder, os.path.join(output_dir, folder))
            print(f"Klasör kopyalandı: {folder}")
    
    # Gerekli dosyaları kopyala
    files_to_copy = ['logo-clear.ico', 'logo-clear.png', 'requirements.txt']
    for file in files_to_copy:
        if os.path.exists(file):
            shutil.copy2(file, output_dir)
            print(f"Dosya kopyalandı: {file}")
    
    # Class mappings
    class_mappings = {}
    
    # Ana dosyayı karıştır
    print("main.py karıştırılıyor...")
    class_mappings = obfuscate_file('main.py', os.path.join(output_dir, 'main.py'), class_mappings)
    
    # Utils klasöründeki dosyaları karıştır
    utils_files = ['license_manager.py', 'hardware_id.py']
    for utils_file in utils_files:
        input_path = os.path.join('utils', utils_file)
        output_path = os.path.join(output_dir, 'utils', utils_file)
        if os.path.exists(input_path):
            print(f"{utils_file} karıştırılıyor...")
            obfuscate_file(input_path, output_path, class_mappings)
    
    print(f"\n✅ Kod karıştırma tamamlandı!")
    print(f"📁 Karıştırılmış dosyalar: {output_dir}/")
    print("🔒 Kodlar başarıyla gizlendi ve karıştırıldı.")

if __name__ == "__main__":
    main() 