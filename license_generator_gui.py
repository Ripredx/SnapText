import tkinter as tk
from tkinter import messagebox
from utils.license_manager import LicenseManager
from datetime import datetime, timedelta
import pyperclip
from PIL import Image, ImageTk
import os, sys

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

class LicenseGeneratorGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("SnapText Lisans Anahtarı Oluşturucu")
        self.root.geometry("520x420")
        self.root.resizable(False, False)
        # Pencere ikonu
        try:
            self.root.iconbitmap(resource_path("logo-clear.ico"))
        except:
            pass
        self.root.configure(bg="#181c1f")

        # Logo ve başlık
        logo_path = resource_path("logo-clear.png")
        if os.path.exists(logo_path):
            logo_img = Image.open(logo_path).resize((64, 64))
            self.logo = ImageTk.PhotoImage(logo_img)
            logo_label = tk.Label(root, image=self.logo, bg="#181c1f")
            logo_label.pack(pady=(18, 2))
        title_label = tk.Label(root, text="SnapText Lisans Anahtarı Oluşturucu", font=("Segoe UI", 16, "bold"), fg="#08e8de", bg="#181c1f")
        title_label.pack(pady=(0, 18))

        # Cihaz ID
        tk.Label(root, text="Cihaz ID:", font=("Segoe UI", 12, "bold"), fg="#fff", bg="#181c1f").pack(pady=(4, 2))
        self.hw_entry = tk.Entry(root, font=("Consolas", 12), width=48, bg="#23282b", fg="#08e8de", insertbackground="#08e8de", borderwidth=2, relief="groove")
        self.hw_entry.pack(pady=(0, 10))

        # Geçerlilik
        tk.Label(root, text="Geçerlilik (gün):", font=("Segoe UI", 12, "bold"), fg="#fff", bg="#181c1f").pack(pady=(4, 2))
        self.days_entry = tk.Entry(root, font=("Consolas", 12), width=12, bg="#23282b", fg="#08e8de", insertbackground="#08e8de", borderwidth=2, relief="groove")
        self.days_entry.pack(pady=(0, 10))
        self.days_entry.insert(0, "365")

        self.generate_btn = tk.Button(root, text="Lisans Anahtarı Oluştur", font=("Segoe UI", 12, "bold"), bg="#08e8de", fg="#181c1f", activebackground="#00bcd4", activeforeground="#fff", command=self.generate_license, borderwidth=0, relief="flat")
        self.generate_btn.pack(pady=(12, 8))

        tk.Label(root, text="Oluşturulan Lisans Anahtarı:", font=("Segoe UI", 11), fg="#fff", bg="#181c1f").pack(pady=(10, 2))
        self.license_text = tk.Text(root, height=4, width=54, font=("Consolas", 10), wrap="word", bg="#23282b", fg="#08e8de", insertbackground="#08e8de", borderwidth=2, relief="groove")
        self.license_text.pack(pady=(0, 8))
        self.license_text.configure(state="disabled")

        self.copy_btn = tk.Button(root, text="Kopyala", font=("Segoe UI", 10), bg="#23282b", fg="#08e8de", activebackground="#00bcd4", activeforeground="#fff", command=self.copy_license, borderwidth=0, relief="flat")
        self.copy_btn.pack(pady=(0, 14))

    def generate_license(self):
        hwid = self.hw_entry.get().strip()
        days = self.days_entry.get().strip()
        if not hwid:
            messagebox.showerror("Hata", "Cihaz ID'si girilmelidir.")
            return
        try:
            days = int(days)
            if days <= 0:
                raise ValueError
        except:
            messagebox.showerror("Hata", "Geçerli bir gün sayısı girin.")
            return
        lm = LicenseManager()
        try:
            license_key = lm.generate_license_key(hwid, days)
            self.license_text.configure(state="normal")
            self.license_text.delete("1.0", tk.END)
            self.license_text.insert("1.0", license_key)
            self.license_text.configure(state="disabled")
        except Exception as e:
            messagebox.showerror("Hata", f"Anahtar oluşturulamadı: {e}")

    def copy_license(self):
        license_key = self.license_text.get("1.0", tk.END).strip()
        if license_key:
            pyperclip.copy(license_key)
            messagebox.showinfo("Kopyalandı", "Lisans anahtarı panoya kopyalandı!")

if __name__ == "__main__":
    root = tk.Tk()
    app = LicenseGeneratorGUI(root)
    root.mainloop() 