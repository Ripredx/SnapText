SnapText – Proje Dokümantasyonu (Detaylı)

## 1) Genel Bakış
SnapText; ekran görüntüsündeki veya yerel dosyadaki görsellerden metin çıkarmaya odaklı, Windows için hazırlanmış Python tabanlı bir masaüstü uygulamasıdır. Modern bir arayüz (CustomTkinter) ile Tesseract OCR altyapısını birleştirir, sonuçları panoya kopyalar ve kullanımı hızlandıran kısayollar sunar. Uygulama, lisanslama ve donanım ID’si temelli koruma içerir.

## 2) Mimarî ve Modüller
- main.py: Uygulama girişi; UI iskeleti (CustomTkinter), tema yönetimi (dark/light), toolbar, kullanım/ayarlar/yardım bölümleri, ekran yakalama, panoya kopyalama, Tesseract yolu, toast bildirimler, global kısayollar, minimize/restore davranışları.
- utils/hardware_id.py: Donanım kimliği üretimi (CPU, Disk, BIOS, BaseBoard, MAC vb.; Windows için WMI kullanır). Tüm değerler SHA-256 ile karma hâline getirilerek tekil bir HWID elde edilir.
- utils/license_manager.py: Lisans üretimi/aktivasyonu/yenileme; Fernet ile şifreleme, SHA-256 checksum ile bütünlük kontrolü, yedekleme/geri yükleme.
- utils/config_handler.py: Basit JSON konfigürasyon okuma/yazma yardımcıları (genel amaçlı; uygulama çoğunlukla %APPDATA%/SnapText/ altında settings.json kullanır).

### 2.1) Kod Yapısı (main.py yüksek seviye)
- Sınıf: `SnapTextApp(ctk.CTk)` – yaşam döngüsü, tema ve UI kurulumları, olay bağlamaları
- Başlıca metotlar:
  - `initialize_app()`: toolbar ve içerik kartlarının oluşturulması, event-kısayol bağlama
  - `apply_theme() / change_theme()`: `SOFT_PALETTE` ile dark/light renklerin tüm bileşenlere uygulanması
  - `select_image_file() / on_paste_image() / take_screenshot_and_ocr()`: görsel alma akışları
  - `run_ocr(image)`: pytesseract çağrısı, PSM ve dil birleştirme (`tur+eng+osd`)
  - `copy_to_clipboard(text)`: pyperclip ile pano yazımı
  - `get_license_info() / show_license_dialog()`: lisans durumu ve diyalogları
  - `toggle_maximize() / minimize_window()`: pencere durum yönetimi
- Yardımcılar:
  - `resource_path()`: paketli çalıştırmada dosya yollarını çözer
  - `find_tesseract() / ensure_tessdata_prefix()`: Tesseract konumu ve `TESSDATA_PREFIX` ayarı


## 3) Kullanılan Teknolojiler
- Python 3 (Windows odaklı)
- UI: CustomTkinter (temalı CTk bileşenleri), Tkinter
- OCR: Pillow (PIL) + pytesseract (harici Tesseract OCR’a bağlanır)
- Giriş/Çıkış: pyautogui (bölgesel ekran görüntüsü), keyboard (global kısayol), pyperclip (pano)
- Sistem: wmi (Windows), pystray (opsiyonel tepsi ikonu)
- Lisans/Güvenlik: cryptography (Fernet, PBKDF2HMAC), hashlib (SHA-256)
- Paketleme: PyInstaller (tek .exe üretimi, ikon ve veri gömme)

### 3.1) Kütüphaneler ve Sürümler
`requirements.txt` özet:

```
customtkinter==5.2.0
Pillow==10.0.0
pytesseract==0.3.10
keyboard==0.13.5
pyperclip==1.8.2
pyautogui==0.9.54
cryptography==41.0.3
wmi==1.5.1
```

Ekstra (opsiyonel/ortama bağlı): `pystray` (tray entegrasyonu), `PyInstaller` (paketleme)

## 4) Çalışma Akışı (Yüksek Seviye)
1. Uygulama açılışı → lisans kontrolü → lisans yoksa aktivasyon diyaloğu.
2. Kullanım sekmesi: Görsel seç veya hızlı eylemler → OCR → metin panoya yazılır ve arayüzde gösterilir.
3. Ekran yakalama: Ctrl+Shift+Y kısayolu → seçili bölge kaydedilir → OCR → pano.
4. Ayarlar: Tema (dark/light), PSM modu, dil seçimi (tur/eng/osd), kapanınca simgeye küçült vb.
5. Yardım: Kısa kullanım rehberi.

## 5) OCR Boru Hattı
- Görsel alma: Dosya seçim diyaloğu, panodan ImageGrab, ya da pyautogui ile bölgesel ekran görüntüsü.
- Önizleme: Görsel boyut nitelikli şekilde küçültülür (PIL LANCZOS) ve UI’da gösterilir.
- OCR çağrısı: pytesseract.image_to_string(image, lang, config). ‘--psm’ (PSM_OPTIONS), ‘--oem 3’ varsayılan.
- Dil seçimi: Çoklu seçim (‘tur+eng’ gibi) arayüzden oluşturulur.
- Sonuç: Metin metin kutusuna yazdırılır ve panoya kopyalanır.

## 6) Tesseract Entegrasyonu
- Bulma: PATH üzerinde ‘tesseract’ aranır; yoksa common dizinlerde (Program Files, x86, vb.) konumlar denenir.
- TESSDATA_PREFIX: Bulunan tesseract’ın ‘tessdata’ klasörü varsa environment değişkeni ayarlanır.
- Gereklilik: UB-Mannheim build tavsiye edilir ve Türkçe/İngilizce dil paketleri seçilmelidir.

## 7) UI Mimarisi
- Sistem başlık çubuğu (Windows): Pencere başlığı ‘SnapText’, ikon ‘logo-clear.ico’. Uygulama gövdesi CustomTkinter ile çizilir.
- Action Bar: Başlık çubuğunun hemen altında; Görsel Seç, Ekran Yakala (Ctrl+Shift+Y), Panodan Yapıştır (Ctrl+V) ve sağda Kullanım/Ayarlar/Yardım butonları.
- İçerik Alanı: Sol kart (önizleme + “Görsel Seç”), sağ kart (metin çıktı alanı – Cascadia Code monospace), alt/yan boşlukları minimize edilmiş ve tema ile tutarlı renkler.
- Tema: SOFT_PALETTE ile dark/light tüm ana/yan/kart/kenarlık/muted/accent renkleri yönetilir. apply_theme() ile tüm bileşenlere yayılır.

## 8) Tema – Renk Paleti
- Dark:
  - main_bg #22272a, content_bg #262b2f, text #e6edf3, muted #b6c2cf, accent #2dd4bf, border #239e92, selected_bg #2b3338
- Light:
  - main_bg #f3f4f6, content_bg #ffffff, sidebar_bg #eef2f5, text #0f172a, muted #475569, accent #0ea5a5, border #cde7e4, selected_bg #e6f7f7
- Uygulama: action bar ve kartların açık temada siyah/gri kalmaması için açık tonlar atanmıştır. Metin/placeholder ve kart iç zemini açık tema ile uyumlu (#ffffff).

## 9) Kısayollar
- Ctrl+Shift+Y: Bölgesel ekran görüntüsü al → OCR → panoya kopyala.
- Ctrl+V: Panodan görsel al → OCR.
- (Opsiyonel) Ctrl+Alt+S: Pencereyi geri çağırma (tray akışı kullanıldığında yararlı).

## 10) Ayarlar (settings.json)
- Konum: %APPDATA%/SnapText/settings.json
- İçerik:
  - theme: ‘dark’ | ‘light’
  - psm: UI’dan seçilen PSM değeri + açıklaması (eski kayıtlara uyumlu hâlde)
  - langs: ["tur", "eng", "osd"] gibi çoklu seçim
  - minimize_on_close: true/false

## 11) Lisanslama ve Güvenlik
- Donanım ID: WMI ile CPU/Disk/Bios/BaseBoard/MAC vb. birleşip SHA-256 ile özetlenir.
- Lisans verisi: device_id, expires_at, created_at, checksum. Checksum: SHA-256(device_id + expires_at + created_at).
- Lisans anahtarı: JSON → Fernet ile şifrelenir → URL-safe base64 ile kodlanır.
- Dosya konumları: %APPDATA%/SnapText/license.dat (+ .bak yedeği). Hatalarda geri yükleme denenir.

## 12) Loglama & Hata Yakalama
- Tesseract’ın bulunamaması, OCR hataları, UI sırasında beklenmeyen exception’lar, %APPDATA%/SnapText/errorlog_YYYYMMDD_HHMMSS.txt altında tutulur. full traceback içerir.

## 13) Kurulum ve Çalıştırma
1. Python 3.11+ (3.13 desteklenir) kurulu olmalı.
2. Gereksinimler: `pip install -r requirements.txt` (Consolas/Pillow sürümleri ve CustomTkinter mevcut). İsteğe bağlı `pip install pystray`.
3. Tesseract OCR yüklenmeli; UB-Mannheim build (Turkish + English + OSD paketleri). PATH’e tesseract.exe eklenmesi tavsiye edilir.
4. Geliştirme: `python -u main.py` ile çalıştır.
5. Dağıtım: PyInstaller ile tek exe. Örnek: `python -m PyInstaller --noconfirm --onefile --windowed --name SnapText --icon logo-clear.ico --add-data "icons;icons" --add-data "logo-clear.ico;." --add-data "logo-clear.png;." main.py`

## 14) Paketleme Notları
- hook-cryptography ve _tkinter gibi otomatik eklenen hook’lar nedeniyle PyInstaller uyarı dosyaları (`build/SnapText/warn-SnapText.txt`) oluşabilir; kritik olmayan uyarılar güvenlidir.
- Eğer dist/SnapText.exe üzerine yazma hatası (WinError 5) görülürse, işlem sırasında exe’nin açık olmadığından emin olun.

## 15) Dosya/Dizin Yapısı (Özet)
- main.py, README.md, requirements.txt
- icons/ (home.png, settings.png, help.png), logo-clear.ico/png
- utils/
  - hardware_id.py, license_manager.py, config_handler.py
- build/*, dist/* (PyInstaller çıktı/ara dosyaları)

## 16) UI Tasarım Notları
- Sistem başlık çubuğu kullanılmaktadır (Windows default). Uygulama başlığı ‘SnapText’, simge ‘logo-clear.ico’dur.
- İç action bar: Butonlar (Görsel Seç, Ekran Yakala, Panodan Yapıştır, Kullanım/Ayarlar/Yardım). Light ve dark temalarla uyumlu.
- İçerik kartları: Sol (önizleme + buton), Sağ (monospace metin kutusu – Cascadia Code yüklü değilse Consolas).
- Light tema güncellemeleri: siyah/gri kalma problemlerini gidermek için kart ve kapsayıcı renkleri açıldı; metin ve muted metin tonları optimize edildi.

## 17) Sorun Giderme
- Tesseract bulunamadı: PATH’e ekleyin veya UB-Mannheim build’i kurarken “Additional script data” ve Türkçe/İngilizce paketleri seçin.
- OCR bozuk/boş: PSM modunu değiştirin (örn. ‘6 – Tek düzgün blok metin’), dil seçimini doğru yapın.
- Global kısayol çalışmıyor: keyboard modülünün yönetici izinleri veya anti-virüs engellerini kontrol edin.
- Paketleme hataları: `warn-SnapText.txt` dosyasını inceleyin; dist/SnapText.exe açıkken yeniden yazma izin hatası görülebilir.

## 18) Güvenlik / Gizlilik
- Lisans verisi, kullanıcı tarafında şifreli saklanır (Fernet). Donanım ID’si hash’lendiğinden ham değerler depolanmaz.
- Pano/ekran görüntüsü gibi işlemler yerelde çalışır; ağ üzerinden veri gönderilmez.

## 19) Yol Haritası (Öneriler)
- OCR ön işleme (grayscale/threshold/deskew) seçenekleriyle doğruluk iyileştirmeleri.
- Çoklu çıktı formatı (TXT, MD, RTF) ve dışa aktarma.
- Kısayol yönetim ekranı ve kullanıcı tanımlı kısayollar.
- Otomatik güncelleme ve hata raporlama altyapısı.

---
Bu dosya, SnapText projesinin tasarım, teknoloji ve çalışma detaylarını kapsamlı biçimde özetler. Geliştirme/dağıtım sırasında bu rehberi referans almanız yeterlidir.


