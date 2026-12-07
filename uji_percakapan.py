"""
Uji percakapan otomatis untuk Chatbot Bank Sampah (RASA).

Cara pakai (di folder proyek, dengan 3 terminal):
  1) rasa run actions
  2) rasa run --enable-api
  3) python uji_percakapan.py

Hasil: hasil_uji_percakapan.csv (intent harapan, intent prediksi, skor, entity, jawaban bot, status)
"""
import csv
import uuid

import requests

URL_PARSE = "http://localhost:5005/model/parse"
URL_CHAT = "http://localhost:5005/webhooks/rest/webhook"

# (intent harapan, pesan pengguna)
PESAN_UJI = [
    ("sapaan", "Halo min, slmt pagi"),
    ("pendaftaran_nasabah", "Gmn cara daftar jd nasabah?"),
    ("cek_kategori_sampah", "Kresek masuk smph apa ya?"),
    ("harga_sampah", "brp hrg botol plastik bening sekilo?"),
    ("jadwal_operasional", "Bank sampah buka hr apa aja?"),
    ("lokasi_bank_sampah", "Alamat bank sampahnya dmn?"),
    ("tanya_jenis_sampah", "Minyak jelantah diterima gk di bank sampah?"),
    ("edukasi_pengolahan", "Cara buang batre bekas yg aman gimana?"),
    ("panduan_cara_pilah", "Gmn cara bersihin botol plastik sblm disetor?"),
    ("cek_saldo", "Saldo tabungan sy udah masuk blm?"),
    ("harga_sampah", "Kaleng aluminium sekilo dihargai berapa?"),
    ("cek_kategori_sampah", "Popok bekas termasuk sampah apa?"),
    ("edukasi_pengolahan", "Sisa sayur enaknya diapain?"),
    ("perpisahan", "Ok makasih min, udah jelas"),
    ("cek_kategori_sampah", "Kalau botol bekas minyak goreng masuk sampah apa ya?"),
    ("cek_kategori_sampah", "Botol plastik bening masuk sampah apa?"),
    ("cek_kategori_sampah", "Baju bekas masuk sampah apa?"),
    ("harga_sampah", "Berapa harga kardus?"),
    ("tanya_jenis_sampah", "Styrofoam bisa disetor tidak?"),
    ("jadwal_operasional", "Kapan saya bisa nyetor?"),
    ("cek_saldo", "Gimana cara nyairin tabungan?"),
    ("nlu_fallback", "Harga laptop bekas berapa?"),
    ("nlu_fallback", "Siapa presiden Indonesia sekarang?"),
    ("nlu_fallback", "Rekomendasi film bagus dong"),
]

# pesan uji untuk intent baru (tempat sampah, bantuan, cara keluar)
PESAN_UJI_TAMBAHAN = [
    ("jenis_tempat_sampah", "Jenis-jenis tempat sampah apa aja?"),
    ("jenis_tempat_sampah", "tong sampah kuning itu buat apa ya"),
    ("jenis_tempat_sampah", "Tmpt sampah warna merah untuk apa?"),
    ("cek_kategori_sampah", "Kardus dibuang ke tong warna apa?"),
    ("cek_kategori_sampah", "Batre bekas buang ke tempat sampah yg mana?"),
    ("bantuan", "Apa aja yang bisa saya tanyakan?"),
    ("bantuan", "kamu bisa apa aja?"),
    ("cara_keluar", "Bagaimana cara saya keluar?"),
    ("cara_keluar", "gmn cara mengakhiri pembicaraan ini"),
]


def main() -> None:
    baris = []
    benar = 0
    semua = [("Utama", h, p) for h, p in PESAN_UJI] + [("Tambahan", h, p) for h, p in PESAN_UJI_TAMBAHAN]
    for no, (kelompok, harapan, pesan) in enumerate(semua, start=1):
        hasil = requests.post(URL_PARSE, json={"text": pesan}, timeout=30).json()
        intent = hasil.get("intent", {}).get("name")
        skor = hasil.get("intent", {}).get("confidence", 0.0)
        entity = ", ".join(e["value"] for e in hasil.get("entities", [])) or "-"

        # sender baru tiap pesan agar riwayat percakapan tidak memengaruhi hasil
        balasan = requests.post(
            URL_CHAT, json={"sender": str(uuid.uuid4()), "message": pesan}, timeout=30
        ).json()
        jawaban = " | ".join(b.get("text", "") for b in balasan) or "-"

        status = "Sesuai" if intent == harapan else "Tidak sesuai"
        benar += status == "Sesuai"
        baris.append([no, kelompok, pesan, harapan, intent, f"{skor:.2f}", entity, jawaban, status])
        print(f"{no:>2}. {pesan:<55} -> {intent} ({skor:.2f}) [{entity}] {status}")

    with open("hasil_uji_percakapan.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["No", "Kelompok", "Pesan", "Intent Harapan", "Intent Prediksi", "Skor", "Entity", "Jawaban Bot", "Hasil"])
        w.writerows(baris)

    utama = [b for b in baris if b[1] == "Utama"]
    ok_utama = sum(b[-1] == "Sesuai" for b in utama)
    print(f"\nSesuai (24 pesan utama): {ok_utama}/{len(utama)} ({ok_utama / len(utama) * 100:.1f}%)")
    print(f"Sesuai (semua pesan): {benar}/{len(semua)} ({benar / len(semua) * 100:.1f}%)")
    print("Tersimpan di hasil_uji_percakapan.csv")


if __name__ == "__main__":
    main()
