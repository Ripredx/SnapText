import os
import json
from datetime import datetime, timedelta
import base64
import hashlib
import shutil
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from .hardware_id import HardwareID

class LicenseManager:
    def __init__(self):
        self.appdata_dir = os.path.join(os.getenv('APPDATA'), 'SnapText')
        self.license_file = os.path.join(self.appdata_dir, 'license.dat')
        self.license_backup = os.path.join(self.appdata_dir, 'license.dat.bak')
        self.master_key_file = os.path.join(self.appdata_dir, '.master_key')
        os.makedirs(self.appdata_dir, exist_ok=True)
        self.hardware_id = HardwareID()
        self._initialize_master_key()
        self.fernet = Fernet(self._get_encryption_key())

    def _initialize_master_key(self):
        """Master key'i güvenli bir şekilde oluşturur veya yükler"""
        # 32 byte uzunluğunda sabit bir anahtar oluştur
        key = b'12345678901234567890123456789012'  # Tam 32 byte
        
        if not os.path.exists(self.master_key_file):
            with open(self.master_key_file, 'wb') as f:
                f.write(key)
        else:
            # Mevcut anahtarı kontrol et ve güncelle
            with open(self.master_key_file, 'rb') as f:
                data = f.read()
                if data != key:
                    with open(self.master_key_file, 'wb') as f:
                        f.write(key)

    def _regenerate_master_key(self):
        """Master key'i yeniden oluşturur"""
        # Sabit key'i kullan
        fixed_key = b'snaptext2024masterkeysnaptext2024key'  # Tam 32 byte
        fixed_salt = b'snaptext2024'  # 12 byte salt
        with open(self.master_key_file, 'wb') as f:
            f.write(fixed_salt + fixed_key)

    def _get_encryption_key(self):
        """Şifreleme anahtarını döndürür"""
        with open(self.master_key_file, 'rb') as f:
            key = f.read()
        # Fernet için URL-safe base64 ile kodla
        return base64.urlsafe_b64encode(key)

    def _backup_license_file(self):
        """Lisans dosyasının yedeğini alır"""
        if os.path.exists(self.license_file):
            shutil.copy2(self.license_file, self.license_backup)

    def _restore_license_file(self):
        """Lisans dosyasını yedekten geri yükler"""
        if os.path.exists(self.license_backup):
            shutil.copy2(self.license_backup, self.license_file)

    def _verify_license_integrity(self, license_data):
        """Lisans verisinin bütünlüğünü kontrol eder"""
        required_fields = ['device_id', 'expires_at', 'created_at', 'checksum']
        if not all(field in license_data for field in required_fields):
            return False
        
        # Checksum kontrolü
        data_to_check = f"{license_data['device_id']}{license_data['expires_at']}{license_data['created_at']}"
        calculated_checksum = hashlib.sha256(data_to_check.encode()).hexdigest()
        return calculated_checksum == license_data['checksum']

    def generate_license_key(self, device_id, days=30):
        """Belirli bir cihaz ID'si için lisans anahtarı oluşturur"""
        expiry_date = datetime.now() + timedelta(days=days)
        created_at = datetime.now()
        
        # Checksum oluştur
        data_to_hash = f"{device_id}{expiry_date.isoformat()}{created_at.isoformat()}"
        checksum = hashlib.sha256(data_to_hash.encode()).hexdigest()
        
        license_data = {
            'device_id': device_id,
            'expires_at': expiry_date.isoformat(),
            'created_at': created_at.isoformat(),
            'checksum': checksum
        }
        
        # Lisans verisini şifrele
        encrypted = self.fernet.encrypt(json.dumps(license_data).encode())
        return base64.urlsafe_b64encode(encrypted).decode()

    def activate_license(self, license_key):
        """Lisans anahtarını doğrular ve aktifleştirir"""
        try:
            current_device_id = self.hardware_id.get_current_hardware_id()
            
            # Lisans anahtarını çöz
            try:
                encrypted_data = base64.urlsafe_b64decode(license_key.encode())
                decrypted_data = self.fernet.decrypt(encrypted_data)
                license_data = json.loads(decrypted_data.decode())
            except Exception as e:
                return False, "Geçersiz lisans anahtarı!"

            # Lisans bütünlüğünü kontrol et
            if not self._verify_license_integrity(license_data):
                return False, "Lisans verisi bozuk!"

            # Cihaz ID kontrolü
            if license_data['device_id'] != current_device_id:
                return False, "Bu lisans anahtarı başka bir cihaz için oluşturulmuş!"

            # Tarih kontrolü
            expires_at = datetime.fromisoformat(license_data['expires_at'])
            if expires_at < datetime.now():
                return False, "Lisans süresi dolmuş!"

            # Mevcut lisansı yedekle
            self._backup_license_file()

            # Yeni lisansı kaydet
            try:
                with open(self.license_file, 'wb') as f:
                    f.write(encrypted_data)
            except Exception:
                # Hata durumunda yedeği geri yükle
                self._restore_license_file()
                return False, "Lisans kaydedilemedi!"

            return True, "Lisans başarıyla aktifleştirildi!"
        except Exception as e:
            return False, f"Aktivasyon hatası: {str(e)}"

    def check_license(self):
        """Mevcut lisansın geçerliliğini kontrol eder"""
        try:
            if not os.path.exists(self.license_file):
                return False

            # Lisans dosyasını oku
            with open(self.license_file, 'rb') as f:
                encrypted_data = f.read()

            # Lisansı çöz
            decrypted_data = self.fernet.decrypt(encrypted_data)
            license_data = json.loads(decrypted_data.decode())

            # Lisans bütünlüğünü kontrol et
            if not self._verify_license_integrity(license_data):
                return False

            # Cihaz ID kontrolü
            current_device_id = self.hardware_id.get_current_hardware_id()
            if license_data['device_id'] != current_device_id:
                return False

            # Tarih kontrolü
            expires_at = datetime.fromisoformat(license_data['expires_at'])
            return expires_at > datetime.now()

        except Exception:
            # Hata durumunda yedeği geri yüklemeyi dene
            self._restore_license_file()
            return False

    def get_license_info(self):
        """Lisans bilgilerini döndürür"""
        try:
            if not os.path.exists(self.license_file):
                return None

            with open(self.license_file, 'rb') as f:
                encrypted_data = f.read()

            decrypted_data = self.fernet.decrypt(encrypted_data)
            license_data = json.loads(decrypted_data.decode())

            # Lisans bütünlüğünü kontrol et
            if not self._verify_license_integrity(license_data):
                return None

            return license_data
        except Exception:
            return None

    def renew_license(self, days=30):
        """Mevcut lisansı yeniler"""
        try:
            current_info = self.get_license_info()
            if not current_info:
                return False, "Geçerli lisans bulunamadı!"

            new_license_key = self.generate_license_key(
                current_info['device_id'],
                days
            )
            return self.activate_license(new_license_key)
        except Exception as e:
            return False, f"Lisans yenileme hatası: {str(e)}" 