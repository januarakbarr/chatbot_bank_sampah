"""
Fungsi bersama untuk normalisasi teks dan pencarian objek sampah.

Dipakai oleh:
  - normalizer.py        (komponen pipeline RASA)
  - sync_dataset.py      (membuat data/nlu.yml dari dataset_sampah.json)
  - actions/actions.py   (custom action)
"""
import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

PATH_DATASET = Path(__file__).resolve().parent.parent / "dataset_sampah.json"


def muat_dataset(path: Path = PATH_DATASET) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def normalisasi_teks(teks: str, kamus: Dict[str, str]) -> str:
    """Huruf kecil, buang tanda baca, ganti singkatan/kata gaul ke kata baku.

    Jika hasil penggantian berupa frasa yang awalnya sudah ditulis pengguna,
    awalan itu tidak diulang. Contoh: "kertas koran" tetap "kertas koran",
    bukan "kertas kertas koran"; "kantong kresek" menjadi "kantong plastik".
    Dengan aturan ini normalisasi bersifat idempoten (dijalankan dua kali
    hasilnya sama), sehingga posisi entity pada data latih tidak bergeser.
    """
    teks = teks.lower()
    teks = re.sub(r"[^a-z0-9\s]", " ", teks)
    hasil: List[str] = []
    for token in teks.split():
        ganti = kamus.get(token, token).split()
        for k in range(len(ganti) - 1, 0, -1):
            if hasil[-k:] == ganti[:k]:
                ganti = ganti[k:]
                break
        hasil.extend(ganti)
    return " ".join(hasil)


def kelompok_tong(kategori: str) -> Optional[str]:
    """Petakan kategori di database_sampah ke kunci warna_tempat_sampah."""
    k = kategori.lower()
    if "b3" in k:
        return "b3"
    if k.startswith("organik"):
        return "organik"
    if k.startswith("residu"):
        return "residu"
    if k.startswith("limbah cair"):
        return None  # minyak jelantah tidak dibuang ke tong sampah
    if "kertas" in k and "multilayer" not in k:
        return "kertas"
    return "anorganik"


def info_tempat_buang(kategori: str, harga: str, warna_tong: Dict[str, list]) -> str:
    """Kalimat tentang tempat sampah (warna tong) untuk satu objek."""
    kunci = kelompok_tong(kategori)
    if kunci is None or kunci not in warna_tong:
        return ("Tempat buang: jangan dibuang ke tempat sampah atau saluran air. Simpan dalam botol "
                "tertutup lalu setor ke Bank Sampah.")
    warna, keterangan = warna_tong[kunci]
    teks = f"Tempat buang: tempat sampah warna {warna} ({keterangan})."
    if harga.strip().startswith("Rp"):
        teks += " Jika bersih, sebaiknya disetor ke Bank Sampah agar bernilai tabungan."
    return teks


def cari_objek(teks_normal: str, daftar_objek) -> Optional[str]:
    """Cari nama objek terpanjang yang muncul utuh (per kata) di dalam teks."""
    for objek in sorted(daftar_objek, key=len, reverse=True):
        if re.search(r"(?<![a-z0-9])" + re.escape(objek) + r"(?![a-z0-9])", teks_normal):
            return objek
    return None


def rentang_objek(teks_normal: str, daftar_objek) -> List[Tuple[int, int, str]]:
    """Semua posisi objek di dalam teks tanpa tumpang tindih (yang terpanjang didahulukan)."""
    terpakai: List[Tuple[int, int, str]] = []
    for objek in sorted(daftar_objek, key=len, reverse=True):
        pola = r"(?<![a-z0-9])" + re.escape(objek) + r"(?![a-z0-9])"
        for m in re.finditer(pola, teks_normal):
            if all(m.end() <= a or m.start() >= b for a, b, _ in terpakai):
                terpakai.append((m.start(), m.end(), objek))
    return sorted(terpakai)
