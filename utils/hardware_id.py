import platform
import uuid
import hashlib
import os
import json
from pathlib import Path
import subprocess
import re

# Windows için wmi modülünü import et
if platform.system() == 'Windows':
    import wmi

class HardwareID:
    def __init__(self):
        if platform.system() == 'Windows':
            self.wmi = wmi.WMI()
        else:
            self.wmi = None
    
    def get_cpu_id(self):
        if platform.system() == 'Windows':
            try:
                cpu_info = self.wmi.Win32_Processor()[0]
                return cpu_info.ProcessorId.strip()
            except:
                return ""
        else:
            try:
                # Linux için CPU ID
                with open('/proc/cpuinfo', 'r') as f:
                    for line in f:
                        if line.startswith('Serial'):
                            return line.split(':')[1].strip()
                return ""
            except:
                return ""

    def get_disk_id(self):
        if platform.system() == 'Windows':
            try:
                disk_info = self.wmi.Win32_DiskDrive()[0]
                return disk_info.SerialNumber.strip()
            except:
                return ""
        else:
            try:
                # Linux için disk ID
                result = subprocess.run(['lsblk', '--nodeps', '-no', 'serial'], capture_output=True, text=True)
                return result.stdout.strip()
            except:
                return ""

    def get_motherboard_id(self):
        if platform.system() == 'Windows':
            try:
                board_info = self.wmi.Win32_BaseBoard()[0]
                return board_info.SerialNumber.strip()
            except:
                return ""
        else:
            try:
                # Linux için motherboard ID
                result = subprocess.run(['dmidecode', '-s', 'baseboard-serial-number'], capture_output=True, text=True)
                return result.stdout.strip()
            except:
                return ""

    def get_bios_id(self):
        if platform.system() == 'Windows':
            try:
                bios_info = self.wmi.Win32_BIOS()[0]
                return bios_info.SerialNumber.strip()
            except:
                return ""
        else:
            try:
                # Linux için BIOS ID
                result = subprocess.run(['dmidecode', '-s', 'bios-serial-number'], capture_output=True, text=True)
                return result.stdout.strip()
            except:
                return ""

    def get_mac_address(self):
        try:
            mac = uuid.getnode()
            return ':'.join(("%012X" % mac)[i:i+2] for i in range(0, 12, 2))
        except:
            return ""

    def generate_hardware_id(self):
        # Tüm donanım bilgilerini birleştir
        hardware_info = [
            self.get_cpu_id(),
            self.get_disk_id(),
            self.get_motherboard_id(),
            self.get_bios_id(),
            self.get_mac_address(),
            platform.machine(),
            platform.processor()
        ]
        
        # Boş olmayan değerleri filtrele
        hardware_info = [info for info in hardware_info if info]
        
        # Bilgileri birleştir ve hash oluştur
        combined_info = "|".join(hardware_info)
        hardware_hash = hashlib.sha256(combined_info.encode()).hexdigest()
        
        return hardware_hash

    def get_current_hardware_id(self):
        """Mevcut donanım kimliğini döndürür"""
        return self.generate_hardware_id() 