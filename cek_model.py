import os
import requests
from dotenv import load_dotenv

# Muat API Key dari file .env
load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")

print("⏳ Sedang bertanya ke server Google model apa yang tersedia untuk API Key kamu...")

# Endpoint resmi Google untuk melihat daftar model
url = f"https://generativelanguage.googleapis.com/v1beta/models?key={API_KEY}"
response = requests.get(url)

if response.status_code == 200:
    data = response.json()
    print("\n✅ DAFTAR MODEL YANG BISA KAMU PAKAI:")
    print("==================================================")
    for model in data.get('models', []):
        # Kita cari model yang bisa untuk text generation (generateContent)
        if "generateContent" in model.get("supportedGenerationMethods", []):
            print("👉", model["name"])
    print("==================================================")
    print("💡 Tips: Salin salah satu nama di atas (tanpa tulisan 'models/') untuk dimasukkan ke app.py!")
else:
    print("❌ Gagal mengambil daftar model:", response.text)