import os
from flask import Flask, render_template, request, jsonify
import requests
from dotenv import load_dotenv
import pypdf
import zipfile
import xml.etree.ElementTree as ET

load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")

app = Flask(__name__)

# Fungsi Jalan Ninja: Ekstrak teks tanpa perlu C++ Build Tools!
def ekstrak_teks_dokumen(file_obj, filename):
    teks_dokumen = ""
    try:
        if filename.endswith('.pdf'):
            pdf_reader = pypdf.PdfReader(file_obj)
            for page in pdf_reader.pages:
                if page.extract_text():
                    teks_dokumen += page.extract_text() + "\n"
                    
        elif filename.endswith('.docx'):
            # Membongkar file .docx tanpa library eksternal (Pure Python!)
            with zipfile.ZipFile(file_obj) as z:
                xml_content = z.read('word/document.xml')
            tree = ET.XML(xml_content)
            paragraphs = []
            for node in tree.iter():
                if node.tag.endswith('}t') and node.text:
                    paragraphs.append(node.text)
            teks_dokumen = "\n".join(paragraphs)
            
        elif filename.endswith('.txt'):
            teks_dokumen = file_obj.read().decode('utf-8', errors='ignore')
        else:
            teks_dokumen = "Format file tidak didukung untuk ekstraksi teks langsung."
    except Exception as e:
        print("Error ekstraksi teks:", e)
        teks_dokumen = "Gagal membaca isi dokumen."
    
    # Ambil maksimal 15.000 karakter agar proses API tetap super cepat
    return teks_dokumen[:15000]

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/generate-plan', methods=['POST'])
def generate_plan():
    try:
        topik = request.form.get('topik', 'Generative AI')
        durasi = request.form.get('durasi', '2 Jam')
        gaya_belajar = request.form.get('gaya_belajar', 'Praktik dan Coding')
        level_pemahaman = request.form.get('level_pemahaman', 'Pemula / Awam')

        file_materi = request.files.get('file_materi')
        konteks_dokumen = ""
        if file_materi and file_materi.filename != '':
            print("⏳ Sedang membaca file dokumen:", file_materi.filename)
            isi_teks = ekstrak_teks_dokumen(file_materi, file_materi.filename.lower())
            konteks_dokumen = f"\n\n[DOKUMEN REFERENSI MATERI KULIAH DARI USER ({file_materi.filename})]:\n{isi_teks}\n"

        if not API_KEY:
            return jsonify({"error": "API Key tidak ditemukan di file .env!"}), 500

        # Model gemini-2.5-flash yang super cepat dan cerdas
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={API_KEY}"

        prompt_teks = f"""
        Kamu adalah "DailySkill AI", autonomous AI Agent dan Tutor Pribadi yang cerdas untuk mahasiswa.
        
        Data Profil & Request Mahasiswa Hari Ini:
        - Topik / Target Belajar: {topik}
        - Total Waktu Tersedia: {durasi}
        - Gaya Belajar Pilihan: {gaya_belajar}
        - Tingkat Pemahaman Mahasiswa saat ini: {level_pemahaman}
        {konteks_dokumen}

        ATURAN ADAPTASI TINGKAT PEMAHAMAN (SANGAT PENTING!):
        1. Jika Level = "Pemula / Awam (Mulai dari nol)": Jelaskan materi dengan bahasa yang SANGAT SEDERHANA, gunakan analogi kehidupan sehari-hari, hindari jargon teknis yang rumit tanpa penjelasan.
        2. Jika Level = "Menengah (Sudah paham dasar)": Jelaskan langsung pada konsep inti, arsitektur cara kerja, dan implementasi teknis dasar.
        3. Jika Level = "Mahir / Ahli (Pendalam & Studi Kasus)": Berikan materi tingkat lanjut, studi kasus kompleks, optimasi kode/sistem, dan analisis mendalam.

        ATURAN PENGGUNAAN DOKUMEN REFERENSI:
        - Jika ada [DOKUMEN REFERENSI MATERI KULIAH] di atas, JADIKAN DOKUMEN ITU SEBAGAI SUMBER UTAMA MATERI! Bedah isi presentasi/dokumen tersebut agar mahasiswa paham apa yang diajarkan dosennya dengan bahasa yang disesuaikan dengan level pemahaman mereka.

        ATURAN STRUKTUR JSON:
        1. Jika Gaya Belajar = "Latihan Soal & Review": Buat minimal 2-3 soal pilihan ganda di dalam array 'soal_kuis' (berdasarkan materi dokumen/topik).
        2. WAJIB balas HANYA dengan teks JSON murni yang valid tanpa tambahan markdown, dengan struktur persis seperti ini:
        {{
          "judul_agenda": "Judul Agenda Belajar (Sesuaikan dengan level & topik)",
          "total_durasi": "{durasi}",
          "daftar_sesi": [
            {{
              "waktu": "09:00 - 09:45",
              "aktivitas": "Nama aktivitas atau materi",
              "tipe": "Teori & Membaca / Latihan Soal & Review / Praktik & Coding / Istirahat",
              "target_output": "Hasil nyata yang dicapai di sesi ini",
              "materi_konten": "Isi materi bacaan/coding yang disesuaikan dengan LEVEL PEMAHAMAN mahasiswa dan DOKUMEN REFERENSI (jika ada).",
              "soal_kuis": [
                {{
                  "pertanyaan": "Pertanyaan kuis?",
                  "pilihan": ["A. Pilihan 1", "B. Pilihan 2", "C. Pilihan 3", "D. Pilihan 4"],
                  "jawaban_benar": "A",
                  "pembahasan": "Penjelasan detail mengapa A benar."
                }}
              ]
            }}
          ],
          "tips_saran": "Tips khusus untuk mahasiswa level {level_pemahaman}"
        }}
        """

        payload = {
            "contents": [{
                "parts": [{"text": prompt_teks}]
            }],
            "generationConfig": {
                "temperature": 0.7,
                "responseMimeType": "application/json"
            }
        }

        headers = {"Content-Type": "application/json"}
        response = requests.post(url, headers=headers, json=payload)
        response_data = response.json()

        if response.status_code == 200:
            hasil_json_teks = response_data['candidates'][0]['content']['parts'][0]['text']
            return hasil_json_teks, 200, {'Content-Type': 'application/json'}
        else:
            print("\n================ ❌ ERROR DARI GOOGLE API ❌ ================")
            print("Detail Error:", response_data)
            pesan_error = response_data.get('error', {}).get('message', 'Google menolak request.')
            return jsonify({"error": f"Ditolak Google: {pesan_error}"}), response.status_code

    except Exception as e:
        print("\n❌ ERROR SISTEM LOKAL:", str(e))
        return jsonify({"error": f"Terjadi kesalahan sistem lokal: {str(e)}"}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)