from typing import Any, Dict, List, Optional, Text

from rasa_sdk import Action, Tracker
from rasa_sdk.executor import CollectingDispatcher

from .teks_utils import cari_objek, info_tempat_buang, muat_dataset, normalisasi_teks

_DATA = muat_dataset()
DB_SAMPAH: Dict[str, list] = _DATA.get("database_sampah", {})
KAMUS: Dict[str, str] = _DATA.get("kamus_normalisasi", {})
WARNA_TONG: Dict[str, list] = _DATA.get("warna_tempat_sampah", {})

DAFTAR_HARGA_UMUM = (
    "Daftar perkiraan harga komoditas utama Bank Sampah:\n"
    "  - Botol Plastik Bening (PET): Rp3.000 - Rp3.500 / kg\n"
    "  - Kardus Bekas Kering: Rp1.500 - Rp2.000 / kg\n"
    "  - Kaleng Aluminium: Rp10.000 - Rp12.000 / kg\n"
    "  - Kaleng Besi/Sarden: Rp1.800 - Rp2.500 / kg\n"
    "  - Botol Kaca Utuh: Rp500 - Rp1.000 / kg"
)


def tentukan_objek(tracker: Tracker) -> Optional[str]:
    """Ambil objek sampah yang dimaksud pengguna.

    1. Nilai entity dari DIETClassifier, jika (setelah dinormalisasi) ada di database
       atau mengandung nama objek di database.
    2. Nama objek terpanjang yang muncul langsung di teks pesan.
    Jika DIET hanya menangkap sebagian nama (misalnya "botol plastik" padahal
    pesan menyebut "botol plastik bening"), nama yang lebih lengkap dipakai.
    """
    dari_entity = None
    for nilai in tracker.get_latest_entity_values("objek_sampah"):
        nilai_normal = normalisasi_teks(str(nilai), KAMUS)
        dari_entity = nilai_normal if nilai_normal in DB_SAMPAH else cari_objek(nilai_normal, DB_SAMPAH.keys())
        if dari_entity:
            break
    teks = normalisasi_teks(tracker.latest_message.get("text", ""), KAMUS)
    dari_teks = cari_objek(teks, DB_SAMPAH.keys())
    if dari_entity and dari_teks and dari_entity in dari_teks:
        return dari_teks
    return dari_entity or dari_teks


def bisa_ditampung(harga: str) -> bool:
    return harga.strip().startswith("Rp")


class ActionCekKategoriSampah(Action):
    def name(self) -> Text:
        return "action_cek_kategori_sampah"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        objek = tentukan_objek(tracker)
        if objek:
            kategori, harga, saran = DB_SAMPAH[objek]
            dispatcher.utter_message(
                text=f"Barang '{objek}' termasuk kategori sampah {kategori}.\n"
                     f"  Saran penanganan: {saran}\n"
                     f"  {info_tempat_buang(kategori, harga, WARNA_TONG)}"
            )
        else:
            dispatcher.utter_message(
                text="Silakan sebutkan nama barang spesifiknya (contoh: botol plastik, kardus, kaleng sarden, "
                     "atau sisa sayur) agar saya bisa menentukan kategorinya."
            )
        return []


class ActionCekHargaSampah(Action):
    def name(self) -> Text:
        return "action_cek_harga_sampah"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        objek = tentukan_objek(tracker)
        if objek:
            _, harga, saran = DB_SAMPAH[objek]
            if bisa_ditampung(harga):
                dispatcher.utter_message(
                    text=f"Perkiraan nilai tukar '{objek}' saat ini adalah {harga} "
                         "(harga dapat berubah mengikuti kondisi pasar pengepul)."
                )
            else:
                dispatcher.utter_message(
                    text=f"Barang '{objek}' tidak ditampung di Bank Sampah sehingga tidak memiliki harga.\n"
                         f"  Saran penanganan: {saran}"
                )
        else:
            dispatcher.utter_message(text=DAFTAR_HARGA_UMUM)
        return []


class ActionTanyaJenisSampah(Action):
    def name(self) -> Text:
        return "action_tanya_jenis_sampah"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        objek = tentukan_objek(tracker)
        if objek:
            kategori, harga, saran = DB_SAMPAH[objek]
            if bisa_ditampung(harga):
                dispatcher.utter_message(
                    text=f"Ya, '{objek}' ({kategori}) dapat disetor ke Bank Sampah dengan perkiraan harga {harga}.\n"
                         f"  Persiapan: {saran}"
                )
            else:
                dispatcher.utter_message(
                    text=f"Maaf, '{objek}' ({kategori}) belum dapat ditampung di Bank Sampah.\n"
                         f"  Saran penanganan: {saran}\n"
                         f"  {info_tempat_buang(kategori, harga, WARNA_TONG)}"
                )
        else:
            dispatcher.utter_message(response="utter_tanya_jenis_sampah")
        return []
