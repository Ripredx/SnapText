import json
import os

def get_default_config():
    return {
        "theme": "dark",
        "shortcut": "ctrl+shift+y",
        "autostart": False,
        "ocr_psm": 6,
        "ocr_oem": 3,
        "ocr_lang": "tur+eng"
    }

def load_config():
    if not os.path.exists("config.json"):
        save_config(get_default_config())
    with open("config.json", "r", encoding="utf-8") as f:
        return json.load(f)

def save_config(config):
    with open("config.json", "w", encoding="utf-8") as f:
        json.dump(config, f, indent=4, ensure_ascii=False) 