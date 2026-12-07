import sys
from pathlib import Path
from typing import Any, Dict, List, Text

from rasa.engine.graph import ExecutionContext, GraphComponent
from rasa.engine.recipes.default_recipe import DefaultV1Recipe
from rasa.engine.storage.resource import Resource
from rasa.engine.storage.storage import ModelStorage
from rasa.shared.nlu.constants import TEXT
from rasa.shared.nlu.training_data.message import Message
from rasa.shared.nlu.training_data.training_data import TrainingData

sys.path.insert(0, str(Path(__file__).resolve().parent))

from actions.teks_utils import muat_dataset, normalisasi_teks

try:
    KAMUS_NORMALISASI: Dict[Text, Text] = muat_dataset().get("kamus_normalisasi", {})
except FileNotFoundError:
    KAMUS_NORMALISASI = {}


@DefaultV1Recipe.register(
    DefaultV1Recipe.ComponentType.MESSAGE_TOKENIZER,
    is_trainable=False,
)
class IndonesianSlangNormalizer(GraphComponent):
    """Mengubah singkatan dan kata gaul menjadi kata baku sebelum tokenisasi.

    Data latih di data/nlu.yml sudah dinormalisasi oleh sync_dataset.py,
    sehingga pada saat training komponen ini tidak mengubah teks dan posisi
    anotasi entity tetap tepat. Pada saat chatbot dipakai, pesan pengguna
    dinormalisasi dengan aturan yang sama.
    """

    def __init__(self, config: Dict[Text, Any]) -> None:
        self.config = config

    @classmethod
    def create(
        cls,
        config: Dict[Text, Any],
        model_storage: ModelStorage,
        resource: Resource,
        execution_context: ExecutionContext,
    ) -> "IndonesianSlangNormalizer":
        return cls(config)

    def process_training_data(self, training_data: TrainingData) -> TrainingData:
        for example in training_data.training_examples:
            teks_asli = example.get(TEXT)
            if teks_asli:
                example.set(TEXT, normalisasi_teks(teks_asli, KAMUS_NORMALISASI))
        return training_data

    def process(self, messages: List[Message]) -> List[Message]:
        for message in messages:
            teks_asli = message.get(TEXT)
            if teks_asli:
                message.set(TEXT, normalisasi_teks(teks_asli, KAMUS_NORMALISASI))
        return messages
