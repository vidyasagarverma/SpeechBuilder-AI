from fastapi import APIRouter
from pydantic import BaseModel
from pathlib import Path
import json

router = APIRouter()

ROOT_DIR = Path(__file__).resolve().parents[2]
STORAGE_DIR = ROOT_DIR / "storage"
LANGUAGE_FILE = STORAGE_DIR / "languages.json"

DEFAULT_LANGUAGES = ["Hindi", "Magahi", "Bhojpuri", "Tamil", "Malayalam"]


class LanguageRequest(BaseModel):
    language: str


def load_languages():
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)

    if not LANGUAGE_FILE.exists():
        LANGUAGE_FILE.write_text(
            json.dumps(DEFAULT_LANGUAGES, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )

    return json.loads(LANGUAGE_FILE.read_text(encoding="utf-8"))


def save_languages(languages):
    LANGUAGE_FILE.write_text(
        json.dumps(languages, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )


@router.get("/")
def get_languages():
    return {
        "languages": load_languages()
    }


@router.post("/add")
def add_language(request: LanguageRequest):
    languages = load_languages()
    language = request.language.strip()

    if language and language not in languages:
        languages.append(language)
        save_languages(languages)

    return {
        "message": "Language saved",
        "languages": languages
    }