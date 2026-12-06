from fastapi import APIRouter, UploadFile, File, Form
from pathlib import Path
import json
from datetime import datetime
import re

router = APIRouter()

ROOT_DIR = Path(__file__).resolve().parents[2]
MASTER_DIR = ROOT_DIR / "master_datasets"
STORAGE_DIR = ROOT_DIR / "storage"
LANGUAGE_CONFIG_FILE = STORAGE_DIR / "language_config.json"


def slugify(text: str):
    text = text.strip().lower()
    text = re.sub(r"\s+", "_", text)
    text = re.sub(r"[^a-zA-Z0-9_\-]", "", text)

    if not text:
        text = "speaker"

    return text


def get_language_metadata(language: str):
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)

    if not LANGUAGE_CONFIG_FILE.exists():
        LANGUAGE_CONFIG_FILE.write_text(
            json.dumps({}, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )

    config = json.loads(
        LANGUAGE_CONFIG_FILE.read_text(encoding="utf-8")
    )

    metadata = config.get(language, {})

    return {
        "script": metadata.get("script", "Unknown"),
        "language_family": metadata.get("language_family", "Unknown")
    }


@router.post("/save")
async def save_sample(
    project_id: str = Form(...),
    language: str = Form(...),
    sentence_id: str = Form(""),
    speaker_name: str = Form(...),
    gender_tag: str = Form("unknown"),
    prosody_tag: str = Form("neutral"),
    speed_tag: str = Form("normal_speed"),
    voice_style_tag: str = Form("natural"),
    text: str = Form(...),
    audio: UploadFile = File(...)
):
    project_dir = MASTER_DIR / project_id
    audio_dir = project_dir / "audio"

    audio_dir.mkdir(parents=True, exist_ok=True)

    samples_file = project_dir / "samples.json"
    used_sentences_file = project_dir / "used_sentences.json"

    if samples_file.exists():
        samples = json.loads(samples_file.read_text(encoding="utf-8"))
    else:
        samples = []

    language_metadata = get_language_metadata(language)

    script = language_metadata["script"]
    language_family = language_metadata["language_family"]

    speaker_slug = slugify(speaker_name)
    sample_number = len(samples) + 1

    sample_id = f"{speaker_slug}_sample_{sample_number:05d}"
    audio_filename = f"{sample_id}.webm"
    audio_path = audio_dir / audio_filename

    content = await audio.read()
    audio_path.write_bytes(content)

    sample = {
        "sample_id": sample_id,
        "sentence_id": sentence_id,
        "language": language,
        "script": script,
        "language_family": language_family,
        "speaker_name": speaker_name,
        "gender_tag": gender_tag,
        "prosody_tag": prosody_tag,
        "speed_tag": speed_tag,
        "voice_style_tag": voice_style_tag,
        "text": text,
        "audio_path": f"audio/{audio_filename}",
        "tags": {
            "script": script,
            "language_family": language_family,
            "gender": gender_tag,
            "prosody": prosody_tag,
            "speed": speed_tag,
            "voice_style": voice_style_tag
        },
        "created_at": datetime.now().isoformat()
    }

    samples.append(sample)

    samples_file.write_text(
        json.dumps(samples, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    if used_sentences_file.exists():
        used_sentences = json.loads(
            used_sentences_file.read_text(encoding="utf-8")
        )
    else:
        used_sentences = []

    if sentence_id and sentence_id not in used_sentences:
        used_sentences.append(sentence_id)

    used_sentences_file.write_text(
        json.dumps(used_sentences, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    metadata_file = project_dir / "metadata.json"

    if metadata_file.exists():
        metadata = json.loads(metadata_file.read_text(encoding="utf-8"))
    else:
        metadata = {
            "project_id": project_id,
            "language": language,
            "script": script,
            "language_family": language_family,
            "speakers": [],
            "total_samples": 0
        }

    metadata["script"] = script
    metadata["language_family"] = language_family

    if speaker_name not in metadata.get("speakers", []):
        metadata.setdefault("speakers", []).append(speaker_name)

    metadata["total_samples"] = len(samples)
    metadata["updated_at"] = datetime.now().isoformat()

    metadata_file.write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    return {
        "message": "Audio sample saved",
        "sample": sample,
        "total_samples": len(samples)
    }