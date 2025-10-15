import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk, ImageEnhance, ImageFilter, ImageOps
import pytesseract
import os
import sys
import logging
from datetime import datetime
from customtkinter import CTkImage
import threading
import keyboard
import tempfile
import time
import traceback
import shutil
import pyperclip
import pyautogui
import json
try:
    import pystray
except Exception:
    pystray = None
# --- Lisanslama için eklenenler ---
from utils.license_manager import LicenseManager
from utils.hardware_id import HardwareID

# Tesseract yolunu bul
def find_tesseract():
    # Önce PATH'te tesseract var mı kontrol et
    path_tesseract = shutil.which('tesseract')
    if path_tesseract:
        print(f"PATH'te tesseract bulundu: {path_tesseract}")
        # PATH'teki tesseract için TESSDATA_PREFIX ayarlamaya gerek yok
        return path_tesseract
    
    # PATH'te yoksa belirli konumlara bak
    possible_paths = [
        r'C:\Program Files\Tesseract-OCR\tesseract.exe',
        r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
        r'C:\Tesseract-OCR\tesseract.exe',
        os.path.join(os.path.dirname(sys.executable), 'Tesseract-OCR', 'tesseract.exe'),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), 'Tesseract-OCR', 'tesseract.exe')
    ]
    
    for path in possible_paths:
        if os.path.exists(path):
            # Tesseract bulundu, tessdata klasörünü kontrol et (opsiyonel)
            tessdata_dir = os.path.join(os.path.dirname(path), 'tessdata')
            if os.path.exists(tessdata_dir):
                # TESSDATA_PREFIX environment variable'ını ayarla
                os.environ['TESSDATA_PREFIX'] = os.path.dirname(path) + os.sep
                print(f"TESSDATA_PREFIX ayarlandı: {os.environ['TESSDATA_PREFIX']}")
            return path
    return None

# Tesseract yolunu ayarla
tesseract_path = find_tesseract()
if tesseract_path:
    pytesseract.pytesseract.tesseract_cmd = tesseract_path
    print(f"Tesseract bulundu: {tesseract_path}")
    print(f"TESSDATA_PREFIX: {os.environ.get('TESSDATA_PREFIX', 'Ayarlanmamış')}")
else:
    # Tesseract bulunamadıysa, daha kapsamlı hata mesajı
    error_msg = ("Tesseract OCR bulunamadı!\n\n"
                 "Lütfen Tesseract OCR'ı kurun:\n"
                 "1. https://github.com/UB-Mannheim/tesseract/wiki adresinden indirin\n"
                 "2. Türkçe dil paketini de seçin\n"
                 "3. Kurulum sonrası uygulamayı yeniden başlatın")
    print("HATA: Tesseract bulunamadı!")
    # Sadece GUI modunda hata göster
    try:
        messagebox.showerror("Tesseract OCR Bulunamadı", error_msg)
    except:
        pass
    sys.exit(1)

# AppData yolunu ayarla
APPDATA_DIR = os.path.join(os.getenv('APPDATA'), 'SnapText')
os.makedirs(APPDATA_DIR, exist_ok=True)
LOG_PATH = os.path.join(APPDATA_DIR, 'errorlog.txt')
SETTINGS_PATH = os.path.join(APPDATA_DIR, 'settings.json')

# Log dosyası ayarı (her hata için ayrı dosya, detaylı traceback)
def log_error(e, func_name=None):
    now = datetime.now().strftime('%Y%m%d_%H%M%S')
    log_file = os.path.join(APPDATA_DIR, f'errorlog_{now}.txt')
    with open(log_file, 'w', encoding='utf-8') as f:
        f.write(f"Zaman: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        if func_name:
            f.write(f"Fonksiyon: {func_name}\n")
        f.write(f"Hata Tipi: {type(e).__name__}\n")
        f.write(f"Hata Mesajı: {str(e)}\n")
        f.write("Traceback:\n")
        f.write(traceback.format_exc())

# Tema ayarları
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# Yumuşak/profesyonel tema paleti
SOFT_PALETTE = {
    "dark": {
        "sidebar_bg": "#1f2427",
        "main_bg": "#22272a",
        "content_bg": "#262b2f",
        "text": "#e6edf3",
        "muted_text": "#b6c2cf",
        "accent": "#2dd4bf",        # daha yumuşak turkuaz
        "accent_hover": "#22c1ad",
        "selected_bg": "#2b3338",
        "border": "#239e92"
    },
    "light": {
        "sidebar_bg": "#eef2f5",
        "main_bg": "#f3f4f6",
        "content_bg": "#ffffff",
        "text": "#0f172a",
        "muted_text": "#475569",
        "accent": "#0ea5a5",
        "accent_hover": "#0891b2",
        "selected_bg": "#e6f7f7",
        "border": "#cde7e4"
    }
}

# PSM ve OEM açıklamaları
PSM_OPTIONS = {
    "3": "Otomatik sayfa segmentasyonu, OSD yok",
    "4": "Tek sütunlu değişken boyutlu metin",
    "6": "Tek düzgün blok metin",
    "7": "Tek satır metin",
    "8": "Tek kelime",
    "11": "Sparse metin. OSD ile",
    "12": "Sparse metin, OSD yok"
}
LANG_OPTIONS = [
    ("tur", "Türkçe"),
    ("eng", "İngilizce"),
    ("osd", "OSD (Yön Algılama)")
]

ACCENT_COLOR = '#2dd4bf'

# Tipografi (yumuşak görünüm için sistem yazı tipi)
UI_FONT = ("Segoe UI", 12)
UI_FONT_BOLD = ("Segoe UI", 13, "bold")
TITLE_FONT = ("Segoe UI", 20, "bold")
# Monospace font (Cascadia Code)
try:
    MONO_FONT = ("Cascadia Code", 13)
except Exception:
    MONO_FONT = ("Consolas", 13)

# Genel ölçekleme (hafif büyüterek piksel hissini azalt)
try:
    ctk.set_widget_scaling(1.05)
    ctk.set_window_scaling(1.0)
except Exception:
    pass

# Başlık çubuğu tercihi
USE_SYSTEM_TITLEBAR = True

# Siyah ikonları otomatik olarak beyaza çeviren fonksiyon
def make_icon_white(img):
    img = img.convert("RGBA")
    datas = img.getdata()
    newData = []
    for item in datas:
        # Siyahı beyaza çevir
        if item[0] < 50 and item[1] < 50 and item[2] < 50 and item[3] > 0:
            newData.append((255, 255, 255, item[3]))
        else:
            newData.append(item)
    img.putdata(newData)
    return img

# PyInstaller ile paketlenmiş dosyalar için dosya yolu bulucu
def resource_path(relative_path):
    """PyInstaller ile paketlenmiş dosyalar için doğru yolu bulur."""
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

class OverlaySelector:
    def __init__(self):
        self.root = tk.Tk()
        self.root.attributes('-fullscreen', True, '-alpha', 0.3)
        self.root.attributes('-topmost', True)
        self.root.configure(bg='black')
        self.start_x = self.start_y = self.end_x = self.end_y = None
        self.rect = None
        self.canvas = tk.Canvas(self.root, highlightthickness=0, bg='black')
        self.canvas.pack(fill='both', expand=True)
        self.canvas.bind('<Button-1>', self.on_mouse_down)
        self.canvas.bind('<B1-Motion>', self.on_mouse_move)
        self.canvas.bind('<ButtonRelease-1>', self.on_mouse_up)
        self.root.bind('<Escape>', lambda e: self.root.quit())
        self.selection_done = threading.Event()
        self.selected_region = None

    def on_mouse_down(self, event):
        self.start_x, self.start_y = event.x, event.y
        self.end_x, self.end_y = event.x, event.y
        if self.rect:
            self.canvas.delete(self.rect)
        self.rect = self.canvas.create_rectangle(
            self.start_x, self.start_y, self.end_x, self.end_y,
            outline=ACCENT_COLOR, width=2)

    def on_mouse_move(self, event):
        self.end_x, self.end_y = event.x, event.y
        if self.rect:
            self.canvas.delete(self.rect)
        self.rect = self.canvas.create_rectangle(
            self.start_x, self.start_y, self.end_x, self.end_y,
            outline=ACCENT_COLOR, width=2)

    def on_mouse_up(self, event):
        self.end_x, self.end_y = event.x, event.y
        self.selected_region = (
            min(self.start_x, self.end_x),
            min(self.start_y, self.end_y),
            abs(self.end_x - self.start_x),
            abs(self.end_y - self.start_y)
        )
        self.root.after(50, self.finish_selection)

    def finish_selection(self):
        self.root.destroy()
        self.selection_done.set()

    def get_selection(self):
        self.root.mainloop()
        self.selection_done.wait()
        return self.selected_region

class LicenseDialog(ctk.CTkToplevel):
    def __init__(self, parent, license_manager):
        super().__init__(parent)
        self.title("Lisans Aktivasyonu")
        self.geometry("420x360")
        self.resizable(False, False)
        self.license_manager = license_manager

        # Pencere simgesi (logo)
        try:
            self.iconbitmap(resource_path("logo-clear.ico"))
        except Exception:
            pass

        # Ana frame
        self.main_frame = ctk.CTkFrame(self)
        self.main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        # Logo (içeride görsel olarak)
        logo_label = None
        try:
            logo_img = Image.open(resource_path("logo-clear.png")).resize((48, 48))
            self.logo = ImageTk.PhotoImage(logo_img)
            logo_label = tk.Label(self.main_frame, image=self.logo, bg="#23282b")
        except Exception:
            logo_label = tk.Label(self.main_frame, text="SnapText", font=("Segoe UI", 18, "bold"), bg="#23282b", fg="#08e8de")
        logo_label.pack(pady=(0, 8))

        # Başlık
        self.title_label = ctk.CTkLabel(
            self.main_frame,
            text="Lisans Aktivasyonu",
            font=("Helvetica", 16, "bold")
        )
        self.title_label.pack(pady=(0, 16))

        # Lisans anahtarı girişi
        self.license_frame = ctk.CTkFrame(self.main_frame)
        self.license_frame.pack(fill="x", padx=10, pady=5)

        self.license_label = ctk.CTkLabel(
            self.license_frame,
            text="Lisans Anahtarı:"
        )
        self.license_label.pack(anchor="w", padx=5)

        self.license_entry = ctk.CTkEntry(
            self.license_frame,
            width=300,
            placeholder_text="Lisans anahtarını girin"
        )
        self.license_entry.pack(fill="x", padx=5, pady=5)

        # Cihaz ID gösterimi
        self.device_frame = ctk.CTkFrame(self.main_frame)
        self.device_frame.pack(fill="x", padx=10, pady=5)

        self.device_label = ctk.CTkLabel(
            self.device_frame,
            text="Cihaz ID:"
        )
        self.device_label.pack(anchor="w", padx=5)

        self.device_id = ctk.CTkLabel(
            self.device_frame,
            text=self.license_manager.hardware_id.get_current_hardware_id(),
            font=("Courier", 12)
        )
        self.device_id.pack(fill="x", padx=5, pady=5)

        # Kopyala butonu
        self.copy_button = ctk.CTkButton(
            self.device_frame,
            text="Cihaz ID'yi Kopyala",
            command=self.copy_device_id,
            width=150
        )
        self.copy_button.pack(pady=5)

        # Durum mesajı
        self.status_label = ctk.CTkLabel(
            self.main_frame,
            text="",
            text_color="red"
        )
        self.status_label.pack(pady=10)

        # Butonlar
        self.button_frame = ctk.CTkFrame(self.main_frame)
        self.button_frame.pack(fill="x", padx=10, pady=10)

        self.activate_button = ctk.CTkButton(
            self.button_frame,
            text="Aktifleştir",
            command=self.activate_license,
            width=150,
            fg_color="#08e8de",
            hover_color="#00bcd4",
            font=("Segoe UI", 13, "bold")
        )
        self.activate_button.pack(side="left", padx=5)

        self.cancel_button = ctk.CTkButton(
            self.button_frame,
            text="İptal",
            command=self.destroy,
            width=150,
            fg_color="gray",
            hover_color="darkgray",
            font=("Segoe UI", 13)
        )
        self.cancel_button.pack(side="right", padx=5)

        # Pencere kapatma kontrolü
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        # Enter tuşu ile aktivasyon
        self.bind("<Return>", lambda e: self.activate_license())

        # Pencereyi modal yap
        self.transient(parent)
        self.grab_set()

        # İlerleme göstergesi
        self.progress_bar = ctk.CTkProgressBar(self.main_frame)
        self.progress_bar.pack(fill="x", padx=10, pady=5)
        self.progress_bar.set(0)
        self.progress_bar.pack_forget()

    def copy_device_id(self):
        """Cihaz ID'yi panoya kopyalar"""
        device_id = self.device_id.cget("text")
        pyperclip.copy(device_id)
        self.show_toast("Cihaz ID kopyalandı!")

    def show_toast(self, message, duration=2000):
        """Geçici bildirim gösterir"""
        self.status_label.configure(text=message, text_color="green")
        self.after(duration, lambda: self.status_label.configure(text=""))

    def show_error(self, message):
        """Hata mesajı gösterir"""
        self.status_label.configure(text=message, text_color="red")

    def activate_license(self):
        """Lisans aktivasyonunu gerçekleştirir"""
        license_key = self.license_entry.get().strip()
        if not license_key:
            self.show_error("Lütfen bir lisans anahtarı girin!")
            return
        
        # İlerleme göstergesini göster
        self.progress_bar.pack(fill="x", padx=10, pady=5)
        self.progress_bar.set(0.3)
        self.update()
        
        # Butonları devre dışı bırak
        self.activate_button.configure(state="disabled")
        self.cancel_button.configure(state="disabled")
        
        try:
            # Lisans aktivasyonunu dene
            success, message = self.license_manager.activate_license(license_key)
            
            if success:
                self.progress_bar.set(1.0)
                self.show_toast("Lisans başarıyla aktifleştirildi!")
                self.update()  # Pencereyi güncelle
                self.after(1000, self.on_success)  # 1 saniye sonra kapat
            else:
                self.progress_bar.pack_forget()
                self.show_error(message)
                self.activate_button.configure(state="normal")
                self.cancel_button.configure(state="normal")
        except Exception as e:
            self.progress_bar.pack_forget()
            self.show_error(f"Beklenmeyen bir hata oluştu: {str(e)}")
            self.activate_button.configure(state="normal")
            self.cancel_button.configure(state="normal")

    def on_success(self):
        """Lisans aktivasyonu başarılı olduğunda çağrılır"""
        try:
            self.destroy()
        except:
            pass

    def on_closing(self):
        """Pencere kapatılırken çalışır"""
        if messagebox.askokcancel("Çıkış", "Lisans aktivasyonunu iptal etmek istediğinize emin misiniz?"):
            self.destroy()

class LicenseRenewalDialog(ctk.CTkToplevel):
    def __init__(self, parent, license_manager):
        super().__init__(parent)
        self.title("Lisans Yenileme")
        self.geometry("400x250")
        self.resizable(False, False)
        self.license_manager = license_manager
        
        # Pencereyi ortala
        self.update_idletasks()
        w = self.winfo_width()
        h = self.winfo_height()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")
        
        # Ana frame
        self.main_frame = ctk.CTkFrame(self)
        self.main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Başlık
        self.title_label = ctk.CTkLabel(
            self.main_frame,
            text="Lisans Yenileme",
            font=("Helvetica", 16, "bold")
        )
        self.title_label.pack(pady=(0, 20))
        
        # Mevcut lisans bilgileri
        self.info_frame = ctk.CTkFrame(self.main_frame)
        self.info_frame.pack(fill="x", padx=10, pady=5)
        
        license_info = self.license_manager.get_license_info()
        if license_info:
            expires_at = datetime.fromisoformat(license_info['expires_at'])
            created_at = datetime.fromisoformat(license_info['created_at'])
            
            self.info_label = ctk.CTkLabel(
                self.info_frame,
                text=f"Oluşturulma: {created_at.strftime('%d.%m.%Y')}\n"
                     f"Bitiş: {expires_at.strftime('%d.%m.%Y')}",
                justify="left"
            )
            self.info_label.pack(pady=5)
        
        # Yenileme süresi seçimi
        self.duration_frame = ctk.CTkFrame(self.main_frame)
        self.duration_frame.pack(fill="x", padx=10, pady=5)
        
        self.duration_label = ctk.CTkLabel(
            self.duration_frame,
            text="Yenileme Süresi:"
        )
        self.duration_label.pack(anchor="w", padx=5)
        
        self.duration_var = ctk.StringVar(value="30")
        self.duration_combo = ctk.CTkComboBox(
            self.duration_frame,
            values=["30", "60", "90", "180", "365"],
            variable=self.duration_var,
            width=150
        )
        self.duration_combo.pack(pady=5)
        
        # Durum mesajı
        self.status_label = ctk.CTkLabel(
            self.main_frame,
            text="",
            text_color="red"
        )
        self.status_label.pack(pady=10)
        
        # Butonlar
        self.button_frame = ctk.CTkFrame(self.main_frame)
        self.button_frame.pack(fill="x", padx=10, pady=10)
        
        self.renew_button = ctk.CTkButton(
            self.button_frame,
            text="Yenile",
            command=self.renew_license,
            width=150
        )
        self.renew_button.pack(side="left", padx=5)
        
        self.cancel_button = ctk.CTkButton(
            self.button_frame,
            text="İptal",
            command=self.destroy,
            width=150,
            fg_color="gray",
            hover_color="darkgray"
        )
        self.cancel_button.pack(side="right", padx=5)
        
        # Pencere kapatma kontrolü
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        # Pencereyi modal yap
        self.transient(parent)
        self.grab_set()
        
        # İlerleme göstergesi
        self.progress_bar = ctk.CTkProgressBar(self.main_frame)
        self.progress_bar.pack(fill="x", padx=10, pady=5)
        self.progress_bar.set(0)
        self.progress_bar.pack_forget()

    def show_toast(self, message, duration=2000):
        """Geçici bildirim gösterir"""
        self.status_label.configure(text=message, text_color="green")
        self.after(duration, lambda: self.status_label.configure(text=""))

    def show_error(self, message):
        """Hata mesajı gösterir"""
        self.status_label.configure(text=message, text_color="red")

    def renew_license(self):
        """Lisans yenileme işlemini gerçekleştirir"""
        try:
            days = int(self.duration_var.get())
            
            # İlerleme göstergesini göster
            self.progress_bar.pack(fill="x", padx=10, pady=5)
            self.progress_bar.set(0.3)
            self.update()
            
            # Butonları devre dışı bırak
            self.renew_button.configure(state="disabled")
            self.cancel_button.configure(state="disabled")
            
            # Lisans yenileme işlemini gerçekleştir
            success, message = self.license_manager.renew_license(days)
            
            if success:
                self.progress_bar.set(1.0)
                self.show_toast("Lisans başarıyla yenilendi!")
                self.after(1000, self.destroy)
            else:
                self.progress_bar.pack_forget()
                self.show_error(message)
                self.renew_button.configure(state="normal")
                self.cancel_button.configure(state="normal")
        except Exception as e:
            self.progress_bar.pack_forget()
            self.show_error(f"Beklenmeyen bir hata oluştu: {str(e)}")
            self.renew_button.configure(state="normal")
            self.cancel_button.configure(state="normal")

    def on_closing(self):
        """Pencere kapatılırken çalışır"""
        if messagebox.askokcancel("Çıkış", "Lisans yenileme işlemini iptal etmek istediğinize emin misiniz?"):
            self.destroy()

class SnapTextApp:
    def __init__(self):
        self.root = ctk.CTk()
        # Tema değişkenlerini başlangıçta oluştur
        self.active_section = tk.StringVar(value="Kullanım")
        self.theme_var = tk.StringVar(value="dark")

        # Sistem başlık çubuğunu kullan
        self.root.overrideredirect(False)
        self.root.geometry("1200x800")
        self.root.minsize(980, 680)
        self.root.grid_rowconfigure(2, weight=1)
        self.root.grid_columnconfigure(1, weight=1)
        self.root.resizable(True, True)

        # Pencereyi ekranın ortasına al
        self.root.update_idletasks()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.root.geometry(f"{w}x{h}+{x}+{y}")

        # Sistem başlık çubuğu: pencere başlık ve icon
        try:
            self.root.title("SnapText")
            self.root.iconbitmap(resource_path("logo-clear.ico"))
        except Exception:
            pass

        # Sistem başlığında sürükleme gereksiz; özel başlık yoksa bağlama
        self._drag_offset = None
        try:
            self.title_bar.bind("<Button-1>", self._start_drag)
            self.title_bar.bind("<B1-Motion>", self._on_drag)
            self.title_label.bind("<Button-1>", self._start_drag)
            self.title_label.bind("<B1-Motion>", self._on_drag)
        except Exception:
            pass

        # Sistem başlık çubuğu ile topmost zorlama yok

        # Yarı saydamlık devre dışı
        try:
            self.root.attributes('-alpha', 1)
        except Exception:
            pass

        # Lisans kontrolü
        self.license_manager = LicenseManager()
        self.hardware_id = HardwareID()
        # Pencere durum bayrağı
        self._is_minimized = False
        
        # Lisans kontrolü yap
        if not self.license_manager.check_license():
            # Ana pencere açık kalsın; modal dialog üstte göstereceğiz
            self.show_license_dialog()
        else:
            self.initialize_app()
            self.root.update()

    def toggle_maximize(self):
        try:
            if self.root.state() == 'zoomed':
                self.root.state('normal')
            else:
                self.root.state('zoomed')
        except Exception:
            pass

    def minimize_window(self):
        try:
            self._is_minimized = True
            self.root.iconify()
        except Exception:
            try:
                self.root.wm_state('iconic')
            except Exception:
                pass

    def _on_map(self, event=None):
        # Map olayında dekorasyon geri gelmişse hemen borderless uygula
        try:
            def _apply_borderless():
                try:
                    self.root.overrideredirect(True)
                    self.root.update_idletasks()
                except Exception:
                    pass
            # Kısa gecikme ile uygula (WM olay sırası için)
            self.root.after(10, _apply_borderless)
        except Exception:
            pass

    def _on_unmap(self, event=None):
        # Sistem minimize edildiğinde çalışır; uygulamanın kapanmasını engeller
        try:
            if self.root.state() == 'iconic':
                self._is_minimized = True
        except Exception:
            pass

    def _show_tray_icon(self):
        try:
            if pystray is None:
                return
            try:
                img = Image.open(resource_path("logo-clear.png")).resize((32, 32))
            except Exception:
                img = Image.new('RGB', (32, 32), color=(45, 212, 191))

            def on_show(icon, item):
                try:
                    icon.stop()
                except Exception:
                    pass
                self._tray = None
                self.restore_window()

            def on_exit(icon, item):
                try:
                    icon.stop()
                except Exception:
                    pass
                self.root.after(0, self.root.destroy)

            menu = pystray.Menu(pystray.MenuItem('Göster', on_show), pystray.MenuItem('Çıkış', on_exit))
            self._tray = pystray.Icon('SnapText', img, 'SnapText', menu)
            threading.Thread(target=self._tray.run, daemon=True).start()
        except Exception:
            pass

    def _start_drag(self, event):
        try:
            self._drag_offset = (event.x_root - self.root.winfo_x(), event.y_root - self.root.winfo_y())
        except Exception:
            self._drag_offset = None

    def _on_drag(self, event):
        if not self._drag_offset:
            return
        x = event.x_root - self._drag_offset[0]
        y = event.y_root - self._drag_offset[1]
        self.root.geometry(f"+{x}+{y}")

    def initialize_app(self):
        """Ana uygulamayı başlat"""
        # active_section zaten oluşturuldu
        
        # Ana pencereyi göster
        self.root.deiconify()
        
        # icons klasöründen ikonları tekrar yükle
        try:
            usage_icon = make_icon_white(Image.open(resource_path("icons/home.png")))
            settings_icon = make_icon_white(Image.open(resource_path("icons/settings.png")))
            help_icon = make_icon_white(Image.open(resource_path("icons/help.png")))
            self.usage_icon = CTkImage(light_image=usage_icon, size=(56, 56))
            self.settings_icon = CTkImage(light_image=settings_icon, size=(56, 56))
            self.help_icon = CTkImage(light_image=help_icon, size=(56, 56))
        except Exception as e:
            log_error(e, "icon_loading")
            self.usage_icon = None
            self.settings_icon = None
            self.help_icon = None

        # Yeni üst toolbar (ikinci başlık çubuğu kullanılmayacak)
        # Bu bölüm kaldırıldı
        # Toolbar satırı

        # Eski sidebar öğeleri kaldırıldı

        # Eski sidebar ikonları kaldırıldı

        # Toolbar düzeninde sekme butonları olmadığı için gerek yok

        # Ana içerik alanı (başlık çubuğunun altında)
        self.main_container = ctk.CTkFrame(self.root, corner_radius=0, fg_color=("#22272a", "#22272a"))
        self.main_container.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=0, pady=0)
        self.root.grid_columnconfigure(1, weight=1)
        self.root.grid_rowconfigure(1, weight=1)
        # 0: action bar, 1: content
        self.main_container.grid_rowconfigure(0, weight=0)
        self.main_container.grid_rowconfigure(1, weight=1)
        self.main_container.grid_columnconfigure(0, weight=1)

        # Uygulama içi toolbar (butonlar)
        self.action_bar = ctk.CTkFrame(self.main_container, height=48, corner_radius=0, fg_color=("#22272a", "#22272a"))
        self.action_bar.grid(row=0, column=0, sticky="new", padx=0, pady=(0, 0))
        self.action_bar.grid_columnconfigure(0, weight=0)
        self.action_bar.grid_columnconfigure(1, weight=1)
        self.action_bar.grid_columnconfigure(2, weight=0)

        left_box = ctk.CTkFrame(self.action_bar, fg_color="transparent")
        left_box.grid(row=0, column=0, padx=8, pady=6, sticky="w")
        self.btn_open = ctk.CTkButton(left_box, text="Görsel Seç", command=self.select_image_file, fg_color=ACCENT_COLOR, hover_color="#22c1ad", corner_radius=10, font=UI_FONT_BOLD)
        self.btn_open.pack(side="left", padx=6)
        self.btn_capture = ctk.CTkButton(left_box, text="Ekran Yakala (Ctrl+Shift+Y)", command=self.take_screenshot_and_ocr, corner_radius=10, font=UI_FONT)
        self.btn_capture.pack(side="left", padx=6)
        self.btn_paste = ctk.CTkButton(left_box, text="Panodan Yapıştır (Ctrl+V)", command=self.on_paste_image, corner_radius=10, font=UI_FONT)
        self.btn_paste.pack(side="left", padx=6)

        right_box = ctk.CTkFrame(self.action_bar, fg_color="transparent")
        right_box.grid(row=0, column=2, padx=8, pady=6, sticky="e")
        self.btn_home = ctk.CTkButton(right_box, text="Kullanım", command=self.show_usage, corner_radius=10, font=UI_FONT)
        self.btn_home.pack(side="left", padx=6)
        self.btn_settings = ctk.CTkButton(right_box, text="Ayarlar", command=self.show_settings, corner_radius=10, font=UI_FONT)
        self.btn_settings.pack(side="left", padx=6)
        self.btn_help = ctk.CTkButton(right_box, text="Yardım", command=self.show_help_tab, corner_radius=10, font=UI_FONT)
        self.btn_help.pack(side="left", padx=6)

        # İçerik alanı (gölgeli kapsayıcılar için boş çerçeve)
        self.content_frame = ctk.CTkFrame(self.main_container, corner_radius=0, fg_color="transparent")
        self.content_frame.grid(row=1, column=0, sticky="nsew", padx=12, pady=12)
        self.content_frame.grid_rowconfigure(0, weight=1)
        self.content_frame.grid_columnconfigure(0, weight=1)

        # Kullanım sekmesi (gölgeli kart görünümü)
        self.usage_shadow = ctk.CTkFrame(self.content_frame, corner_radius=12, fg_color=("#1f2427", "#e6f7f7"))
        self.usage_shadow.grid(row=0, column=0, sticky="nsew")
        self.usage_shadow.grid_rowconfigure(0, weight=1)
        self.usage_shadow.grid_columnconfigure(0, weight=1)
        self.usage_frame = ctk.CTkFrame(self.usage_shadow, corner_radius=18)
        self.usage_frame.grid(row=0, column=0, sticky="nsew")
        self.usage_frame.grid_rowconfigure(0, weight=1)
        self.usage_frame.grid_columnconfigure(0, weight=1)
        self.usage_frame.grid_columnconfigure(1, weight=1)

        # Sol: Görsel önizleme alanı
        # Sol panel kartı
        self.left_shadow = ctk.CTkFrame(self.usage_frame, corner_radius=12, fg_color=("#23282b", "#eef2f5"))
        self.left_shadow.grid(row=0, column=0, sticky="nsew", padx=(24,12), pady=24)
        self.left_shadow.grid_rowconfigure(0, weight=1)
        self.left_shadow.grid_columnconfigure(0, weight=1)
        self.left_frame = ctk.CTkFrame(self.left_shadow, corner_radius=10, fg_color=("#263238", "#ffffff"))
        self.left_frame.grid(row=0, column=0, sticky="nsew", padx=(24,12), pady=24)
        self.left_frame.grid_rowconfigure(0, weight=1)
        self.left_frame.grid_rowconfigure(1, weight=0)
        self.left_frame.grid_columnconfigure(0, weight=1)
        self.preview_label = ctk.CTkLabel(self.left_frame, text="Henüz görsel seçilmedi\n\nGörsel seçebilir veya\npanodan yapıştırabilirsiniz (Ctrl+V)", width=350, height=350, font=UI_FONT)
        self.preview_label.grid(row=0, column=0, padx=16, pady=(16,8), sticky="nsew")
        select_file_btn = ctk.CTkButton(
            self.left_frame,
            text="Görsel Seç",
            command=self.select_image_file,
            fg_color=ACCENT_COLOR,
            hover_color="#22c1ad",
            font=UI_FONT_BOLD,
            corner_radius=12
        )
        select_file_btn.grid(row=1, column=0, pady=(0,16))

        # Sağ: Metin kutusu (daha büyük)
        # Sağ panel kartı
        self.right_shadow = ctk.CTkFrame(self.usage_frame, corner_radius=12, fg_color=("#23282b", "#eef2f5"))
        self.right_shadow.grid(row=0, column=1, sticky="nsew", padx=(12,24), pady=24)
        self.right_shadow.grid_rowconfigure(0, weight=1)
        self.right_shadow.grid_columnconfigure(0, weight=1)
        self.right_frame = ctk.CTkFrame(self.right_shadow, corner_radius=10, fg_color=("#263238", "#ffffff"))
        self.right_frame.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)
        self.right_frame.grid_rowconfigure(0, weight=1)
        self.right_frame.grid_columnconfigure(0, weight=1)
        self.result_text = ctk.CTkTextbox(self.right_frame, font=MONO_FONT, border_width=0, wrap="word")
        self.result_text.grid(row=0, column=0, sticky="nsew", padx=12, pady=12)
        # Metin alanı satır aralığı ve padding
        try:
            self.result_text._textbox.configure(spacing1=6, spacing2=3, spacing3=6, padx=8, pady=8)
        except Exception:
            pass

        # Ayarlar sekmesi (gölgeli kart)
        self.settings_shadow = ctk.CTkFrame(self.content_frame, corner_radius=22, fg_color=("#1b2023", "#1b2023"))
        self.settings_frame = ctk.CTkFrame(self.settings_shadow, corner_radius=18)

        # --- Lisans Bilgileri ---
        license_status, license_days = self.get_license_info()
        self.license_info_label = ctk.CTkLabel(
            self.settings_frame,
            text=f"Lisans Durumu: {'Aktif' if license_status else 'Pasif'}\nKalan Gün: {license_days if license_status else '-'}",
            font=("Segoe UI", 13, "bold"),
            text_color=ACCENT_COLOR if license_status else "#ff6b6b"
        )
        self.license_info_label.pack(anchor="w", pady=(16, 8), padx=32)
        # --- Lisans Bilgileri Sonu ---

        self.settings_title = ctk.CTkLabel(self.settings_frame, text="OCR Ayarları", font=TITLE_FONT, text_color=ACCENT_COLOR)
        self.settings_title.pack(anchor="w", pady=(24, 16), padx=32)
        # Tema switch (başlıksız, yanında yazı değişiyor)
        self.theme_switch = ctk.CTkSwitch(self.settings_frame, text="Koyu Tema", variable=self.theme_var, onvalue="light", offvalue="dark", command=self.change_theme, font=UI_FONT)
        self.theme_switch.pack(anchor="w", padx=32, pady=(0, 10))
        # Not: apply_theme, help_frame oluşturulduktan sonra çağrılacak
        # PSM
        self.psm_label = ctk.CTkLabel(self.settings_frame, text="PSM (Sayfa Segmentasyon Modu):", font=UI_FONT_BOLD)
        self.psm_label.pack(anchor="w", padx=32, pady=(8, 0))
        self.psm_var = ctk.StringVar(value="3")
        self.psm_menu = ctk.CTkOptionMenu(self.settings_frame, values=[f"{k} - {v}" for k,v in PSM_OPTIONS.items()], variable=self.psm_var, command=None, width=260)
        self.psm_menu.pack(anchor="w", padx=32, pady=2)
        # Dil (çoklu seçim)
        self.lang_label = ctk.CTkLabel(self.settings_frame, text="OCR Dili (Çoklu Seçim):", font=UI_FONT_BOLD)
        self.lang_label.pack(anchor="w", padx=32, pady=(8, 0))
        self.lang_vars = {k: tk.BooleanVar(value=(k=="tur")) for k, _ in LANG_OPTIONS}
        self.lang_checkboxes = []
        for k, v in LANG_OPTIONS:
            cb = ctk.CTkCheckBox(self.settings_frame, text=v, variable=self.lang_vars[k], onvalue=True, offvalue=False, font=UI_FONT)
            cb.pack(anchor="w", padx=48, pady=2)
            self.lang_checkboxes.append(cb)
        # Butonlar en alta alındı
        self.settings_frame.pack_propagate(False)
        self.settings_frame.update_idletasks()
        self.settings_frame.configure(height=520)  # Yeterli yükseklik
        # Kapatınca simgeye küçült checkboxu
        self.minimize_on_close_var = tk.BooleanVar(value=False)
        self.minimize_checkbox = ctk.CTkCheckBox(self.settings_frame, text="Kapatınca simgeye küçült", variable=self.minimize_on_close_var, font=UI_FONT)
        self.minimize_checkbox.pack(anchor="w", padx=32, pady=(8, 0))
        # Butonlar en altta
        btn_frame = ctk.CTkFrame(self.settings_frame, fg_color="transparent")
        btn_frame.pack(side="bottom", anchor="e", fill="x", padx=32, pady=(18, 16))
        self.save_settings_btn = ctk.CTkButton(btn_frame, text="Ayarları Kaydet", command=self.save_settings, fg_color=ACCENT_COLOR, hover_color="#22c1ad", font=UI_FONT_BOLD, corner_radius=10)
        self.save_settings_btn.pack(side="left", padx=(0, 12))
        self.reset_btn = ctk.CTkButton(btn_frame, text="Ayarları Sıfırla", command=self.reset_settings, fg_color="#2b3338", hover_color="#353f45", font=UI_FONT, corner_radius=10)
        self.reset_btn.pack(side="left")
        # Pencereyi kapatma davranışını ayarla
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        # Yardım sekmesi (gölgeli kart, gizli)
        self.help_shadow = ctk.CTkFrame(self.content_frame, corner_radius=22, fg_color=("#1b2023", "#1b2023"))
        self.help_frame = ctk.CTkFrame(self.help_shadow, corner_radius=18)
        self.help_label = ctk.CTkLabel(self.help_frame, text="Yardım / Kullanım Rehberi", font=("Segoe UI", 18, "bold"), text_color="#00bcd4")
        self.help_label.pack(anchor="w", pady=(24, 16), padx=32)
        self.help_text = ctk.CTkTextbox(self.help_frame, font=("Consolas", 13), height=400)
        self.help_text.pack(fill="both", expand=True, padx=32, pady=16)
        self.help_text.insert("1.0", """
SnapText Kullanım Rehberi:

1. Ekran Görüntüsü Alma:
   - Ctrl+Shift+Y tuşlarına basın
   - İstediğiniz alanı seçin
   - Metin otomatik olarak kopyalanacaktır

2. Görsel Seçme:
   - 'Görsel Seç' butonuna tıklayın veya
   - Panodan görsel yapıştırın (Ctrl+V)
   - Bilgisayarınızdan bir görsel seçin
   - Metin otomatik olarak kopyalanacaktır

3. Ayarlar:
   - Tema değiştirme
   - OCR ayarları (uzman modu)
   - Dil seçimi

4. Kısayollar:
   - Ctrl+Shift+Y: Ekran görüntüsü alma
   - Ctrl+V: Panodan görsel yapıştırma
""")
        self.help_text.configure(state="disabled")

        # Panodan görsel yapıştırma desteği
        self.root.bind('<Control-v>', self.on_paste_image)

        # Başlangıçta kullanım sekmesi
        self.show_usage()
        self.load_settings()
        # help_frame dahil tüm bileşenler hazır; tema uygula
        try:
            self.apply_theme()
        except Exception:
            pass
        # Global kısayol thread'i başlat
        threading.Thread(target=self.listen_shortcut, daemon=True).start()

    def select_image_file(self):
        file_path = filedialog.askopenfilename(
            title="Görsel Seç",
            filetypes=[
                ("Görsel Dosyaları", "*.png *.jpg *.jpeg *.bmp *.gif *.tiff"),
                ("Tüm Dosyalar", "*.*")
            ]
        )
        if file_path:
            self.process_image(file_path)

    def process_image(self, image_path):
        try:
            image = Image.open(image_path)
            preview = image.copy()
            preview.thumbnail((350, 350), Image.Resampling.LANCZOS)
            ctk_img = CTkImage(light_image=preview, dark_image=preview, size=preview.size)
            self.preview_label.configure(image=ctk_img, text="")
            self.preview_label.image = ctk_img
            
            # OCR işlemi
            text = self.perform_ocr(image)
            
            # Eğer metin boş değilse veya uyarı mesajı değilse
            if text and not text.startswith("Uyarı"):
                self.result_text.delete("1.0", tk.END)
                self.result_text.insert("1.0", text)
                # Panoya kopyala
                self.root.clipboard_clear()
                self.root.clipboard_append(text)
                # Bildirim göster
                self.show_toast("Metin başarıyla panoya kopyalandı!")
            else:
                self.result_text.delete("1.0", tk.END)
                self.result_text.insert("1.0", "Metne dönüştürülebilecek bir içerik bulunamadı.")
                
        except Exception as e:
            self.result_text.delete("1.0", tk.END)
            self.result_text.insert("1.0", f"Hata: {str(e)}")

    def perform_ocr(self, image):
        try:
            # Önce Tesseract'in çalışıp çalışmadığını kontrol et
            try:
                # Test komutu ile Tesseract'in çalışıp çalışmadığını kontrol et
                test_result = pytesseract.get_tesseract_version()
                print(f"Tesseract versiyonu: {test_result}")
            except Exception as e:
                print(f"Tesseract test hatası: {e}")
                return "Tesseract OCR servisi bulunamadı. Lütfen Tesseract'ı yeniden kurun."
            
            # PSM ve dil ayarlarını al
            psm_value = self.psm_var.get().split(" - ")[0]
            selected_langs = [k for k, var in self.lang_vars.items() if var.get()]
            if not selected_langs:
                selected_langs = ["tur"]  # Varsayılan olarak Türkçe
            lang_string = "+".join(selected_langs)
            
            print(f"OCR Parametreleri - PSM: {psm_value}, Diller: {lang_string}")
            
            # OCR işlemini gerçekleştir (OEM sabit 3 olarak ayarlandı)
            custom_config = f'--psm {psm_value} --oem 3'
            print(f"OCR Config: {custom_config}")
            
            text = pytesseract.image_to_string(image, lang=lang_string, config=custom_config)
            
            if text.strip():
                print("OCR başarılı!")
                return text
            else:
                return "Görüntüde metin bulunamadı."
                
        except pytesseract.TesseractError as e:
            error_msg = str(e)
            print(f"Tesseract hatası: {error_msg}")
            
            if "tessdata" in error_msg.lower() or "failed loading language" in error_msg.lower():
                return ("Tesseract dil dosyaları bulunamadı.\n\n"
                       "Çözüm:\n"
                       "1. Tesseract'ı kaldırın\n"
                       "2. https://github.com/UB-Mannheim/tesseract/wiki adresinden\n"
                       "3. 'Additional script data' seçeneğini işaretleyerek yeniden kurun\n"
                       "4. Kurulum sırasında 'Turkish' dilini seçin")
            else:
                log_error(e, func_name="perform_ocr")
                return f"OCR Hatası: {error_msg}"
        except Exception as e:
            log_error(e, func_name="perform_ocr")
            return f"Genel OCR Hatası: {str(e)}"

    def show_usage(self):
        self.active_section.set("Kullanım")
        self.update_sidebar_buttons()
        # Diğer sekmeleri gizle
        try:
            self.settings_shadow.grid_forget()
        except Exception:
            pass
        try:
            self.help_shadow.grid_forget()
        except Exception:
            pass
        # Kullanım kartını göster
        self.usage_shadow.grid(row=0, column=0, sticky="nsew")

    def show_settings(self):
        self.active_section.set("Ayarlar")
        self.update_sidebar_buttons()
        # Diğer sekmeleri gizle
        try:
            self.usage_shadow.grid_forget()
        except Exception:
            pass
        try:
            self.help_shadow.grid_forget()
        except Exception:
            pass
        # Ayarlar kartını yerleştir
        self.settings_shadow.grid(row=0, column=0, sticky="nsew")
        self.settings_shadow.grid_rowconfigure(0, weight=1)
        self.settings_shadow.grid_columnconfigure(0, weight=1)
        self.settings_frame.grid(row=0, column=0, sticky="nsew")

    def apply_theme(self):
        # Tema rengine göre renkleri ayarla
        theme = self.theme_var.get()
        if theme == "light":
            palette = SOFT_PALETTE["light"]
        else:
            palette = SOFT_PALETTE["dark"]
        sidebar_bg = palette["sidebar_bg"]
        main_bg = palette["main_bg"]
        content_bg = palette["content_bg"]
        text_color = palette["text"]
        accent = palette["accent"]
        shadow_bg = main_bg  # Dış kapsayıcılar, yuvarlatılmış köşelerin arkasında farklı renk görünmesin
        # Title bar ve kontrol butonları (sistem başlığı kullanırken yalnızca pencere başlığı)
        try:
            self.root.title("SnapText")
        except Exception:
            pass
        # Toolbar ve ana alanlar
        try:
            self.toolbar.configure(fg_color=sidebar_bg)
        except Exception:
            pass
        self.main_container.configure(fg_color=main_bg)
        self.content_frame.configure(fg_color=main_bg)
        self.usage_frame.configure(fg_color=content_bg)
        self.left_frame.configure(fg_color=content_bg if theme=="dark" else "#ffffff", border_color=accent)
        self.right_frame.configure(fg_color=content_bg if theme=="dark" else "#ffffff", border_color=accent)
        self.result_text.configure(border_color=accent)
        self.settings_frame.configure(fg_color=content_bg)
        self.help_frame.configure(fg_color=content_bg)
        # Gölgeli wrapper renkleri
        try:
            self.usage_shadow.configure(fg_color=shadow_bg)
            self.left_shadow.configure(fg_color=shadow_bg)
            self.right_shadow.configure(fg_color=shadow_bg)
            self.settings_shadow.configure(fg_color=shadow_bg)
            self.help_shadow.configure(fg_color=shadow_bg)
        except Exception:
            pass
        # Label ve butonlar
        # İç logo öğeleri kaldırıldığı için atla
        # Başlık alt çizgi rengi
        try:
            self.title_separator.configure(fg_color=accent)
        except Exception:
            pass
        self.license_info_label.configure(text_color=accent if 'Aktif' in self.license_info_label.cget('text') else "#ff6b6b")
        self.settings_title.configure(text_color=accent)
        self.psm_label.configure(text_color=text_color)
        self.lang_label.configure(text_color=text_color)
        self.minimize_checkbox.configure(text_color=text_color)
        # Sidebar butonlarında çerçeve yerine seçili arka plan kullan
        self.preview_label.configure(text_color=palette["muted_text"], bg_color=content_bg)
        self.result_text.configure(bg_color=content_bg, text_color=text_color)
        self.help_label.configure(text_color=accent)
        # CustomTkinter için help_text widget'ını düzelt
        if hasattr(self.help_text, 'configure'):
            try:
                # CustomTkinter parametreleri deneyelim
                self.help_text.configure(fg_color=content_bg, text_color=text_color)
            except:
                # Eğer bu da çalışmazsa hiç dokunmayalım
                pass

    def change_theme(self):
        ctk.set_appearance_mode(self.theme_var.get())
        # Switch'in yanındaki yazıyı güncelle
        if self.theme_var.get() == "light":
            self.theme_switch.configure(text="Açık Tema")
        else:
            self.theme_switch.configure(text="Koyu Tema")
        self.apply_theme()

    def update_psm_tooltip(self, value):
        pass

    def save_settings(self):
        settings = {
            "theme": self.theme_var.get(),
            "psm": self.psm_var.get(),
            "langs": [k for k, var in self.lang_vars.items() if var.get()]
        }
        try:
            with open(SETTINGS_PATH, "w") as f:
                json.dump(settings, f)
            self.show_toast("Ayarlar kaydedildi!")
        except Exception as e:
            log_error(e, func_name="save_settings")

    def load_settings(self):
        try:
            if os.path.exists(SETTINGS_PATH):
                with open(SETTINGS_PATH, "r") as f:
                    settings = json.load(f)
                self.theme_var.set(settings.get("theme", "dark"))
                self.psm_var.set(settings.get("psm", "3 - " + PSM_OPTIONS["3"]))
                # Çoklu dil yüklemesi (hem eski hem yeni formatı destekle)
                langs = settings.get("langs")
                if langs is None:
                    # Eski format: tek string
                    lang_str = settings.get("lang", "tur")
                    langs = lang_str.split("+")
                for k in self.lang_vars:
                    self.lang_vars[k].set(k in langs)
                self.change_theme()
                self.update_psm_tooltip(self.psm_var.get())
        except Exception as e:
            log_error(e, func_name="load_settings")

    def show_toast(self, message, duration=2000):
        toast = tk.Toplevel()
        toast.overrideredirect(True)
        toast.attributes('-topmost', True)
        toast.attributes('-alpha', 0.85)
        # Yuvarlak köşe efekti için padding ve border
        frame = tk.Frame(toast, bg='#1f2427', bd=0, highlightthickness=0)
        frame.pack(padx=8, pady=8)
        label = tk.Label(frame, text=message, bg='#1f2427', fg=ACCENT_COLOR, font=("Segoe UI", 12, "bold"), padx=24, pady=12)
        label.pack()
        # Sağ üst köşe (biraz aşağıda)
        toast.update_idletasks()
        w, h = toast.winfo_width(), toast.winfo_height()
        sw = toast.winfo_screenwidth()
        x = sw - w - 40
        y = 60
        toast.geometry(f'+{x}+{y}')
        toast.after(duration, toast.destroy)

    def take_screenshot_and_ocr(self):
        selector = OverlaySelector()
        region = selector.get_selection()
        if not region or region[2] == 0 or region[3] == 0:
            return
        time.sleep(0.2)  # Süreyi artır
        screenshot = pyautogui.screenshot(region=region)
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
            screenshot.save(tmp.name)
            tmp_path = tmp.name
        try:
            text = self.perform_ocr(Image.open(tmp_path))
            if text and text.strip() and not text.strip().startswith("Uyarı:") and not text.strip().startswith("OCR Hatası:"):
                pyperclip.copy(text)
                self.root.after(100, lambda: self.show_toast("Metin kopyalandı!"))  # Bildirimi geciktir
            else:
                self.root.after(100, lambda: self.show_toast("Metin bulunamadı!"))
        except Exception as e:
            self.root.after(100, lambda: self.show_toast(f"OCR Hatası: {str(e)}"))
            log_error(e, func_name="take_screenshot_and_ocr")
        finally:
            os.remove(tmp_path)

    def listen_shortcut(self):
        keyboard.add_hotkey('ctrl+shift+y', self.take_screenshot_and_ocr)
        # Kayıp pencereleri geri getirmek için global kısayol
        keyboard.add_hotkey('ctrl+alt+s', lambda: self.restore_window())
        keyboard.wait()

    def restore_window(self):
        try:
            self.root.overrideredirect(False)
            self.root.deiconify()
            self._is_minimized = False
            # Sistem çerçevesi kullanılıyor; borderless uygulama
        except Exception:
            pass

    def reset_settings(self):
        if messagebox.askyesno("Ayarları Sıfırla", "Ayarları sıfırlamak istediğinize emin misiniz?"):
            # Varsayılan ayarlara dön
            self.theme_var.set("dark")
            self.psm_var.set("3 - " + PSM_OPTIONS["3"])
            for k in self.lang_vars:
                self.lang_vars[k].set(k == "tur")
            self.minimize_on_close_var.set(False)
            self.save_settings()

    def on_close(self):
        if self.minimize_on_close_var.get():
            self.root.iconify()
        else:
            self.root.destroy()

    def update_sidebar_buttons(self):
        # Toolbar düzeninde görsel sekme butonları yok; sadece görünür frame'leri yönetiyoruz
        return

    def show_help_tab(self):
        self.active_section.set("Yardım")
        self.update_sidebar_buttons()
        try:
            self.usage_shadow.grid_forget()
        except Exception:
            pass
        try:
            self.settings_shadow.grid_forget()
        except Exception:
            pass
        self.help_shadow.grid(row=0, column=0, sticky="nsew")
        self.help_shadow.grid_rowconfigure(0, weight=1)
        self.help_shadow.grid_columnconfigure(0, weight=1)
        self.help_frame.grid(row=0, column=0, sticky="nsew")

    def show_license_dialog(self):
        """Lisans aktivasyon dialog'unu gösterir"""
        dialog = LicenseDialog(self.root, self.license_manager)
        self.root.wait_window(dialog)
        
        # Dialog kapandıktan sonra lisans durumunu kontrol et
        if self.license_manager.check_license():
            self.root.deiconify()  # Ana pencereyi göster
            self.initialize_app()
            self.root.update()  # Pencereyi güncelle
            self.root.mainloop()  # Event loop'u başlat
        else:
            # UI incelemesi için lisans olmadan da uygulamayı başlat
            self.root.deiconify()
            self.initialize_app()
            self.root.update()
            self.root.mainloop()

    def get_license_info(self):
        """Lisansın aktifliği ve kalan gün bilgisini döndürür"""
        try:
            if not self.license_manager.check_license():
                return False, None
            
            license_data = self.license_manager.get_license_info()
            if not license_data:
                return False, None
                
            expires_at = datetime.fromisoformat(license_data['expires_at'])
            kalan = (expires_at - datetime.now()).days
            if kalan < 0:
                return False, 0
            return True, kalan
        except Exception as e:
            log_error(e, func_name="get_license_info")
            return False, None

    def on_paste_image(self, event=None):
        try:
            from PIL import ImageGrab
            img = ImageGrab.grabclipboard()
            if isinstance(img, Image.Image):
                # Geçici dosya oluştur
                with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
                    img.save(tmp.name, format='PNG')
                    self.process_image(tmp.name)
                    # İşlem bittikten sonra geçici dosyayı sil
                    try:
                        os.unlink(tmp.name)
                    except:
                        pass
        except Exception as e:
            print(f"Pano hatası: {str(e)}")

    def show_license_renewal_dialog(self):
        """Lisans yenileme dialog'unu gösterir"""
        dialog = LicenseRenewalDialog(self.root, self.license_manager)
        self.root.wait_window(dialog)
        
        # Dialog kapandıktan sonra lisans durumunu kontrol et
        if not self.license_manager.check_license():
            self.root.quit()

if __name__ == "__main__":
    app = SnapTextApp()
    app.root.mainloop() 