# CatBot - Manajemen Perawatan Kucing, Chatbot Intent JSON, dan Behavior Decoder

Aplikasi web Flask + SQLAlchemy + Bootstrap 5 (tema mint `#A8E6CF`) dengan fitur:
login (email/password dan Google OAuth), mode tamu, CRUD multi-kucing, chatbot berbasis `intents.json`
dengan riwayat percakapan yang tersimpan, dan Cat Mood & Behavior Decoder (3 input).

## Struktur proyek
```
catbot/
├── app.py               # routes: auth, Google OAuth, CRUD kucing, chat, decoder
├── config.py            # konfigurasi dari .env
├── models.py            # User, Cat, Conversation, ChatHistory (SQLAlchemy)
├── chatbot_engine.py    # mesin pencocokan intent + pemilihan jawaban
├── behavior_data.py     # matriks & logika Behavior Decoder + dokumentasi ilmiah
├── intents.json         # basis pengetahuan chatbot (17 intent)
├── templates/           # base, login, dashboard, cat_form, chat, decoder, partials
├── static/              # css/style.css, js/chat.js, js/decoder.js
├── requirements.txt
└── .env.example         # contoh konfigurasi (salin menjadi .env)
├── ml_intent.py         # model ML klasifikasi intent (TF-IDF + Logistic Regression)
├── evaluate.py          # perbandingan mesin aturan vs ML pada set kalimat uji
├── data/test_set.csv    # 100 kalimat uji berlabel
├── hasil_evaluasi.txt   # keluaran lengkap evaluate.py
```

## Menjalankan
```bash
python3 -m venv venv && source venv/bin/activate     # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # lalu isi SECRET_KEY
python app.py                                          # http://127.0.0.1:5000
```
Database SQLite `catbot.db` dibuat otomatis saat aplikasi pertama kali jalan.
Jika sebelumnya memakai versi lama, hapus `catbot.db` dulu (skema berubah).
Untuk MySQL: `pip install PyMySQL`, lalu di `.env` isi
`DATABASE_URL=mysql+pymysql://user:password@localhost/catbot`.

## Login Google (opsional)
1. Google Cloud Console > APIs & Services > Credentials > Create OAuth client ID (Web application).
2. Authorized redirect URI: `http://127.0.0.1:5000/auth/google/callback` (host harus sama persis dengan yang dibuka di browser).
3. Salin Client ID dan Secret ke `.env`. Tanpa itu, tombol Google nonaktif dan fitur lain tetap jalan.

## Struktur database
```mermaid
erDiagram
  USERS ||--o{ CATS : "punya"
  USERS ||--o{ CONVERSATIONS : "membuat"
  CATS |o--o{ CONVERSATIONS : "dibahas di"
  CONVERSATIONS ||--|{ CHAT_HISTORY : "berisi"
  USERS ||--o{ CHAT_HISTORY : "menulis"
  CATS |o--o{ CHAT_HISTORY : "terkait"
```
Semua relasi bersifat one-to-many. `cat_id` boleh kosong (NULL) untuk chat umum.
Menghapus user/kucing/percakapan menghapus data turunannya (cascade).
Aturan Behavior Decoder disimpan di `behavior_data.py`, bukan di tabel database.

## Riwayat chat
Seperti ChatGPT/Claude: satu kucing (atau chat umum) bisa punya banyak percakapan.
Membuka ruang chat memulai percakapan baru; item di "Riwayat percakapan" bisa dibuka dan dilanjutkan.
Satu percakapan atau semuanya dapat dihapus. Mode tamu tidak menyimpan apa pun.

## Cara kerja chatbot (`chatbot_engine.py`)
1. **Darurat dulu.** Jika pesan memuat salah satu `urgent_keywords`, langsung dijawab intent
   `darurat_kesehatan` (semua langkah ditampilkan).
2. **Normalisasi.** Huruf kecil, buang tanda baca, koreksi typo ringan, lepas akhiran -nya.
3. **Skoring tiap pola.** Frasa pola muncul utuh = skor 1.0; selain itu overlap kata berbobot IDF
   (kata umum seperti "kucing" berbobot kecil). Intent dengan skor tertinggi dipilih.
4. **Threshold dan fallback.** Skor di bawah `threshold` (0.45) atau tanpa kecocokan -> intent `fallback`.
5. **Memilih jawaban** sesuai `response_mode` pada intent:

| `response_mode` | Perilaku |
|---|---|
| `random` | Jawaban acak. Cocok untuk `salam`, `penutup`, `fallback`. |
| `relevant` | Jawaban yang paling sesuai dengan pertanyaan. Memakai `response_keywords` bila ada, jika tidak memakai kemiripan teks (kata berbobot, pemotong imbuhan, bonus frasa berurutan, kamus sinonim). Tanpa sinyal -> jawaban pertama. |
| `all` | Semua jawaban inti ditampilkan (dipakai untuk `darurat_kesehatan`). |

Tiap intent memiliki sekitar 5 jawaban inti; sisanya adalah varian (jawaban inti + kalimat tambahan).
Untuk mode `relevant`, hanya jawaban inti yang dinilai.

## Format `intents.json`
```json
{
  "meta": {...},
  "threshold": 0.45,
  "disclaimer": "...",
  "urgent_keywords": ["kejang", "muntah darah", "..."],
  "quick_replies": [ {"label": "Vaksin", "message": "Jadwal vaksin kucing"} ],
  "synonyms": { "tidak boleh": ["hindari", "dihindari"] },
  "intents": [
    { "tag": "...", "description": "...", "response_mode": "random | relevant | all",
      "patterns": ["..."], "responses": ["..."],
      "response_keywords": [["kata", "kunci"], ["..."]] }
  ]
}
```
- `quick_replies` boleh teks biasa atau objek `{label, message}`.
- `synonyms` (opsional) menambah kamus sinonim bawaan di `chatbot_engine.py`.
- `response_keywords` (opsional): daftar ke-i dipasangkan dengan `responses[i]`.
- `{nama_kucing}` pada respons diganti nama kucing aktif, atau "si meong" pada chat umum.
- Menambah pola (`patterns`) adalah cara paling efektif agar chatbot mengenali pertanyaan baru.
- Catatan: pola `kucing tidak mau makan` muncul di dua intent (`jadwal_makan` dan `kesehatan_kucing`);
  yang dipakai adalah intent yang lebih dulu di file.

## Behavior Decoder
Sistem pakar berbasis aturan: skor berbobot (ekor 0.35, telinga 0.35, suara 0.30) ditambah aturan
kombinasi khusus R1-R6. Sumber rujukan: ASPCA, International Cat Care, Bradshaw (2013), Overall (2013).
Bobot adalah operasionalisasi penulis atas deskripsi pada literatur, bukan hasil studi kuantitatif.
Penjelasan lengkap ada di docstring `behavior_data.py`. Verifikasi ulang sitasi sebelum dipakai di laporan.

## Evaluasi: mesin aturan vs machine learning

Mesin aturan (`chatbot_engine.py`) dibandingkan dengan model ML (`ml_intent.py`) pada set kalimat uji yang sama.

**Cara menjalankan**
```bash
pip install -r requirements.txt
python evaluate.py > hasil_evaluasi.txt
```

**Metode**
- **Mesin aturan:** skoring pola berbobot IDF, `threshold` 0,45, dan gerbang kata darurat (`urgent_keywords`).
- **ML:** TF-IDF karakter (n-gram 2-5 per kata) + Logistic Regression. Data latih: 320 pola dari `intents.json` (16 intent). Intent `fallback` tidak punya pola, jadi dipakai ambang peluang 0,30: peluang tertinggi di bawah ambang diprediksi `fallback`.
- **Data uji:** `data/test_set.csv`, 100 kalimat (84 kalimat untuk 16 intent, 16 kalimat di luar cakupan berlabel `fallback`). Tidak ada kalimat uji yang sama dengan pola latih (dicek otomatis oleh `evaluate.py`).

**Hasil**

| Metode | Benar | Akurasi | Macro-F1 |
|---|---|---|---|
| Mesin aturan | 84 dari 100 | 0,840 | 0,840 |
| ML (TF-IDF + Logistic Regression) | 88 dari 100 | 0,880 | 0,882 |

Intent yang paling sulit:

| Intent | Recall aturan | Recall ML |
|---|---|---|
| stres_adaptasi | 0,40 | 0,60 |
| jadwal_makan | 0,60 | 0,60 |
| kesehatan_kucing | 0,67 | 0,67 |
| darurat_kesehatan | **1,00** | 0,80 |

Rincian lengkap per intent dan daftar kalimat yang salah ada di `hasil_evaluasi.txt`.

**Analisis**
- ML unggul sedikit (selisih 4 kalimat). Ia lebih tahan terhadap parafrase, imbuhan, dan bahasa sehari-hari, misalnya "cara bersihin telinga kucing gimana", "kucing takut sama suara petasan", dan "kucing jantan bisa dikebiri umur berapa", yang salah di mesin aturan tetapi benar di ML. Penyebabnya, n-gram karakter menangkap kemiripan kata berimbuhan.
- Mesin aturan lebih aman untuk kondisi darurat. "Kucing saya habis ditabrak motor" tertangkap gerbang kata darurat, tetapi ML menganggapnya `fallback`. Karena itu recall darurat aturan 1,00 dan ML 0,80.
- Mesin aturan juga cenderung salah pada kalimat tanpa kata kunci di pola ("pagi bot" dan "berapa kali seminggu bulu kucing perlu disisir" jatuh ke fallback). Ia pun bisa terkecoh kata umum: "jam berapa sekarang" (di luar topik) salah dikenali sebagai `jadwal_makan`.
- Kedua metode sama-sama salah pada 8 kalimat. Sebagian karena kata gaul yang tidak ada di data latih ("lemes banget", "biar kucing tetap adem") dan sebagian karena intent yang beririsan ("obat cacing" antara `kesehatan_kucing` dan `vaksin_steril`; "cemas terus dan sembunyi" antara `stres_adaptasi` dan `perilaku_kucing`).
- Pada `fallback`, kedua metode punya recall tinggi (0,94 dan 1,00) tetapi precision rendah (0,75 dan 0,73): banyak kalimat yang sebenarnya dalam cakupan ikut dianggap di luar cakupan.

**Keterbatasan**
- Set uji hanya 100 kalimat dan satu kali pengujian. Selisih 4 poin persen belum tentu bermakna secara statistik.
- Data latih kecil (320 pola, banyak yang mirip satu sama lain), sehingga model mudah menghafal.
- Label sebagian kalimat bisa diperdebatkan karena intent beririsan.
- Ambang peluang ML (0,30) belum disetel pada data validasi terpisah.
- Perbandingan belum sepenuhnya setara: mesin aturan memakai gerbang kata darurat, sedangkan ML tidak.
-  Set uji 100 kalimat dibuat dengan bantuan AI (Claude) sehingga label sebagian kalimat adalah penilaian pembuatnya dan dapat diperdebatkan.

**Kesimpulan:** pada set uji ini ML sedikit lebih akurat, tetapi mesin aturan lebih andal untuk kasus darurat. Pendekatan gabungan (aturan dahulu, ML untuk kalimat yang jatuh ke fallback) adalah arah pengembangan berikutnya.

## Keamanan dan Git
- `.env`, `venv/`, dan `*.db` sudah ada di `.gitignore`. Jangan pernah meng-commit `.env`.
- Semua form dan permintaan `/api/*` dilindungi CSRF. Password disimpan sebagai hash.
- Informasi kesehatan bersifat umum dan bukan pengganti dokter hewan.
