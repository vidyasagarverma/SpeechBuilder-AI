from fastapi import APIRouter
from pathlib import Path
import json
import re
import random

router = APIRouter()

ROOT_DIR = Path(__file__).resolve().parents[2]

LANGUAGE_TEXT_DIR = ROOT_DIR / "language_texts"
MASTER_DATASET_DIR = ROOT_DIR / "master_datasets"


def safe_name(text: str):
    text = text.strip().lower()
    text = re.sub(r"\s+", "_", text)
    text = re.sub(r"[\\/:\*\?\"<>\|]", "", text)
    return text


def generate_sentence(language: str):
    generated = [
        f"{language} भाषा हमारी पहचान का महत्वपूर्ण हिस्सा है।",
        f"{language} भाषा को आने वाली पीढ़ियों के लिए बचाना जरूरी है।",
        f"{language} बोलने वाले लोगों की कहानियां बहुत मूल्यवान हैं।",
        f"{language} भाषा में ज्ञान और संस्कृति दोनों मौजूद हैं।",
        f"{language} भाषा को AI की मदद से आगे बढ़ाया जा सकता है।"
    ]

    return random.choice(generated)


@router.get("/next/{language}")
def get_next_sentence(language: str):
    language_slug = safe_name(language)

    language_file = LANGUAGE_TEXT_DIR / f"{language_slug}.txt"
    project_dir = MASTER_DATASET_DIR / language_slug

    project_dir.mkdir(parents=True, exist_ok=True)
    LANGUAGE_TEXT_DIR.mkdir(parents=True, exist_ok=True)

    used_file = project_dir / "used_sentences.json"

    if not used_file.exists():
        used_file.write_text(
            json.dumps([], ensure_ascii=False, indent=2),
            encoding="utf-8"
        )

    if not language_file.exists():
        language_file.write_text("", encoding="utf-8")

    sentences = [
        line.strip()
        for line in language_file.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    used_sentence_ids = json.loads(
        used_file.read_text(encoding="utf-8")
    )

    for index, sentence in enumerate(sentences, start=1):
        sentence_id = f"{language_slug}_{index:05d}"

        if sentence_id not in used_sentence_ids:
            return {
                "language": language,
                "sentence_id": sentence_id,
                "sentence": sentence,
                "source": "text_file"
            }

    new_sentence = generate_sentence(language)

    with language_file.open("a", encoding="utf-8") as file:
        file.write(new_sentence + "\n")

    new_index = len(sentences) + 1
    sentence_id = f"{language_slug}_{new_index:05d}"

    return {
        "language": language,
        "sentence_id": sentence_id,
        "sentence": new_sentence,
        "source": "generated"
    }