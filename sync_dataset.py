"""
Membuat data/nlu.yml dan daftar intent di domain.yml dari dataset_sampah.json.

Jalankan setiap kali dataset_sampah.json diubah, sebelum `rasa train`:
    python sync_dataset.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from actions.teks_utils import muat_dataset, normalisasi_teks, rentang_objek

BASE_DIR = Path(__file__).resolve().parent
NLU_PATH = BASE_DIR / "data" / "nlu.yml"
DOMAIN_PATH = BASE_DIR / "domain.yml"


def anotasikan_kalimat(kalimat: str, daftar_objek: list) -> str:
    """Beri label [objek](objek_sampah) tanpa label bersarang.

    Objek yang lebih panjang didahulukan, dan objek yang posisinya sudah
    berada di dalam label lain dilewati. Contoh:
    "kardus mi instan masuk sampah apa" -> "[kardus mi instan](objek_sampah) masuk sampah apa"
    """
    hasil, akhir = [], 0
    for mulai, selesai, objek in rentang_objek(kalimat, daftar_objek):
        hasil.append(kalimat[akhir:mulai])
        hasil.append(f"[{objek}](objek_sampah)")
        akhir = selesai
    hasil.append(kalimat[akhir:])
    return "".join(hasil)


def sinkronkan() -> None:
    data = muat_dataset()
    kamus: dict = data.get("kamus_normalisasi", {})
    db_sampah: dict = data.get("database_sampah", {})
    dataset_intent: dict = data.get("dataset_intent", {})
    daftar_objek = list(db_sampah.keys())

    lines_nlu = ['version: "3.1"', "", "nlu:"]
    for intent, kalimat_list in dataset_intent.items():
        lines_nlu.append(f"  - intent: {intent}")
        lines_nlu.append("    examples: |")
        sudah = set()
        for kalimat in kalimat_list:
            # kalimat dinormalisasi dulu agar sama dengan teks yang dilihat model
            kalimat_normal = normalisasi_teks(kalimat, kamus)
            if not kalimat_normal or kalimat_normal in sudah:
                continue
            sudah.add(kalimat_normal)
            lines_nlu.append(f"      - {anotasikan_kalimat(kalimat_normal, daftar_objek)}")
        lines_nlu.append("")

    lines_nlu.append("  - lookup: objek_sampah")
    lines_nlu.append("    examples: |")
    for objek in daftar_objek:
        lines_nlu.append(f"      - {objek}")

    NLU_PATH.parent.mkdir(parents=True, exist_ok=True)
    NLU_PATH.write_text("\n".join(lines_nlu).strip() + "\n", encoding="utf-8")

    if DOMAIN_PATH.exists():
        domain_text = DOMAIN_PATH.read_text(encoding="utf-8")
        if "intents:" in domain_text and "\nentities:" in domain_text:
            intent_lines = [f"  - {i}" for i in dataset_intent.keys()]
            if "nlu_fallback" not in dataset_intent:
                intent_lines.append("  - nlu_fallback")
            intent_block = "intents:\n" + "\n".join(intent_lines)
            start_idx = domain_text.index("intents:")
            end_idx = domain_text.index("\nentities:", start_idx)
            domain_text = domain_text[:start_idx] + intent_block + domain_text[end_idx:]
            DOMAIN_PATH.write_text(domain_text, encoding="utf-8")

    print(f"[Sukses] {NLU_PATH.name} dan {DOMAIN_PATH.name} berhasil disinkronkan dari dataset_sampah.json.")


if __name__ == "__main__":
    sinkronkan()
