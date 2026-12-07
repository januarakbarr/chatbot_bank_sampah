# Chatbot Bank Sampah & Pemilah Sampah

Chatbot berbahasa Indonesia berbasis **Natural Language Processing (NLP)** yang membantu warga memilah sampah rumah tangga dan mendapatkan informasi layanan Bank Sampah. Chatbot dibangun dengan framework **RASA** dan memahami bahasa sehari-hari, termasuk singkatan dan salah ketik seperti "gmn", "brp hrg", atau "kresek".

Proyek ini dibuat untuk tugas mata kuliah **Kecerdasan Buatan**, Program Studi Teknik Informatika, Fakultas Teknik dan Teknologi Kemaritiman, Universitas Maritim Raja Ali Haji (2026), oleh **Kelompok H**.

---

## Apa yang bisa ditanyakan?

| Topik | Contoh pertanyaan |
|---|---|
| Kategori dan tempat buang sampah | "Kresek masuk smph apa ya?" |
| Jenis dan warna tempat sampah | "Tong sampah kuning buat apa?" |
| Cara memilah dan menyiapkan sampah | "Gmn cara bersihin botol plastik sblm disetor?" |
| Cara mengolah sampah di rumah | "Sisa sayur enaknya diapain?" |
| Sampah yang diterima Bank Sampah | "Minyak jelantah diterima gk?" |
| Harga sampah | "Brp hrg botol plastik bening sekilo?" |
| Jadwal dan lokasi Bank Sampah | "Bank sampah buka hr apa aja?" |
| Pendaftaran nasabah dan saldo | "Gmn cara daftar jd nasabah?" |
| Bantuan dan cara keluar | "Apa aja yang bisa saya tanyakan?" |

Contoh percakapan:

```
Anda : Kresek masuk smph apa ya?
Bot  : Barang 'kantong plastik' termasuk kategori sampah Anorganik (Plastik HDPE/LDPE).
         Saran penanganan: Pastikan plastik bersih dan tidak terkena minyak.
         Tempat buang: tempat sampah warna Kuning (sampah anorganik). Jika bersih,
         sebaiknya disetor ke Bank Sampah agar bernilai tabungan.
```

---

## Cara kerja

```mermaid
flowchart LR
    A[Pesan pengguna] --> B[Normalisasi<br/>kamus 549 entri]
    B --> C[Tokenisasi]
    C --> D[Ekstraksi fitur<br/>kata, karakter,<br/>lookup, leksikal]
    D --> E[DIETClassifier<br/>intent + entity]
    E --> F{Skor >= 0,35?}
    F -- Tidak --> G[nlu_fallback<br/>minta klarifikasi]
    F -- Ya --> H[RulePolicy]
    H --> I[Respons statis]
    H --> J[Custom action<br/>baca dataset_sampah.json]
```

1. **Normalisasi.** Komponen `IndonesianSlangNormalizer` mengubah teks menjadi huruf kecil, membuang tanda baca, dan mengganti singkatan dengan kata baku. Contohnya, "Gmn cara pilah kardus??" diubah menjadi "bagaimana cara pilah kardus", dan "kresek" menjadi "kantong plastik".
2. **Tokenisasi dan ekstraksi fitur.** Kalimat dipecah per kata, lalu diubah menjadi fitur numerik: frekuensi kata, potongan huruf 1 sampai 4 karakter agar tahan salah ketik, penanda nama objek sampah dari lookup table, dan fitur leksikal.
3. **Klasifikasi.** `DIETClassifier` menentukan **intent** (maksud pengguna, ada 14) sekaligus mengenali **entity** `@objek_sampah` (nama barang).
4. **Fallback.** Jika skor tertinggi di bawah 0,35, atau dua intent teratas hampir sama kuat (selisih kurang dari 0,1), chatbot meminta pengguna memperjelas pertanyaannya.
5. **Respons.** Sebelas intent dijawab dengan respons baku. Pertanyaan tentang kategori, harga, dan barang yang bisa disetor dijawab oleh *custom action* yang mengambil data dari `dataset_sampah.json`, termasuk warna tempat sampahnya.

### Data

| Komponen | Jumlah |
|---|---|
| Intent | 14 |
| Kalimat latih | 231 |
| Objek sampah (entity) | 44 |
| Entri kamus normalisasi | 549 |
| Warna tempat sampah | 5 (Hijau, Kuning, Biru, Merah, Abu-abu) |

Semua data disimpan di **satu berkas**, `dataset_sampah.json`. Skrip `sync_dataset.py` mengubahnya menjadi data latih RASA (`data/nlu.yml`): kalimat dinormalisasi, kalimat ganda dibuang, dan nama objek sampah diberi label entity secara otomatis.

### Struktur folder

```
chatbot_bank_sampah/
├── actions/
│   ├── actions.py          # custom action: kategori, harga, jenis sampah
│   └── teks_utils.py       # normalisasi teks dan pencarian nama objek
├── data/
│   ├── nlu.yml             # data latih (dibuat oleh sync_dataset.py)
│   ├── rules.yml           # aturan intent -> respons
│   └── stories.yml         # contoh alur percakapan
├── models/                 # model hasil rasa train
├── results/                # hasil rasa test nlu (cross-validation)
├── config.yml              # pipeline NLU dan policy
├── domain.yml              # intent, entity, respons, action
├── endpoints.yml           # alamat server action
├── dataset_sampah.json     # sumber data utama
├── normalizer.py           # komponen IndonesianSlangNormalizer
├── sync_dataset.py         # dataset_sampah.json -> data/nlu.yml
├── uji_percakapan.py       # uji otomatis 33 pesan
└── hasil_uji_percakapan.csv
```

---

## Cara menjalankan

### 1. Persiapan

Butuh **Python 3.8 sampai 3.10**, karena RASA 3 belum mendukung versi yang lebih baru.

```bash
git clone https://github.com/januarakbarr/chatbot_bank_sampah.git
cd chatbot_bank_sampah

python -3.10 -m venv venv_rasa

venv_rasa\Scripts\activate
py -m pip install --upgrade pip setuptools wheel
py -m pip install rasa rasa-sdk
```

### 2. Latih model

```bash
python sync_dataset.py     # buat data/nlu.yml dari dataset_sampah.json
rasa train                 # hasil model ada di folder models/
```

Jalankan ulang kedua perintah ini setiap kali `dataset_sampah.json` diubah.

### 3. Mengobrol dengan chatbot

Buka dua terminal, aktifkan venv di keduanya:

```bash
# terminal 1
rasa run actions

# terminal 2
rasa shell
```

Ketik `/stop` atau tekan `Ctrl+C` untuk keluar.

### 4. Menguji model

```bash
# evaluasi 5-fold cross-validation, hasil di folder results/
rasa test nlu --cross-validation --folds 5
```

Uji percakapan otomatis memakai tiga terminal:

```bash
# terminal 1
rasa run actions
# terminal 2
rasa run --enable-api
# terminal 3
python uji_percakapan.py   # hasil di hasil_uji_percakapan.csv
```

---

## Hasil

### 5-fold cross-validation

| Metrik | Bagian | Data latih | Data uji |
|---|---|---|---|
| Accuracy | Intent | 1,000 | **0,918** (± 0,026) |
| Precision | Intent | 1,000 | 0,933 (± 0,026) |
| F1-score | Intent | 1,000 | **0,914** (± 0,026) |
| F1-score | Entity | 0,999 | **0,930** (± 0,011) |

- Sepuluh dari 14 intent memiliki F1-score di atas 0,90. Yang terbaik adalah `harga_sampah` (1,00).
- Dua intent terlemah adalah `panduan_cara_pilah` (0,67) dan `edukasi_pengolahan` (0,69), karena kalimatnya mirip: sama-sama berbentuk "bagaimana cara … sampah …".
- Confusion matrix dan laporan per intent ada di folder [`results/`](results/).

### Uji percakapan (33 pesan)

| Kelompok pesan | Jumlah | Sesuai |
|---|---|---|
| Dalam cakupan intent | 30 | 30 (100%) |
| Di luar topik | 3 | 0 (0%) |
| **Total** | **33** | **30 (90,9%)** |

Rincian setiap pesan, skor, entity, dan jawaban chatbot ada di [`hasil_uji_percakapan.csv`](hasil_uji_percakapan.csv).

### Keterbatasan

- Pesan di luar topik, misalnya "Siapa presiden Indonesia sekarang?", belum tertolak. Model tetap memaksakannya ke intent terdekat dengan skor tinggi.
- Barang yang belum terdaftar di `dataset_sampah.json` tidak bisa dijawab kategorinya. Chatbot akan meminta pengguna menyebutkan nama barang.
- Data harga, jadwal, dan lokasi masih contoh dan perlu disesuaikan dengan Bank Sampah yang sebenarnya.
