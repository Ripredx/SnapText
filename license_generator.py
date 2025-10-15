import sys
import json
from datetime import datetime, timedelta
from utils.license_manager import LicenseManager

if __name__ == "__main__":
    print("SnapText Lisans Anahtarı Oluşturucu")
    hardware_id = input("Cihaz ID'si: ").strip()
    days = input("Kaç gün geçerli olacak? (örn: 365): ").strip()
    try:
        days = int(days)
    except:
        print("Geçersiz gün sayısı!")
        sys.exit(1)
    lm = LicenseManager()
    license_key = lm.generate_license_key(hardware_id, days)
    print("\nOluşturulan Lisans Anahtarı:")
    print(license_key) 