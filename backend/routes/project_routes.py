from fastapi import APIRouter
from pydantic import BaseModel
from pathlib import Path
import json
from datetime import datetime
import re


router = APIRouter()

ROOT_DIR = Path(__file__).resolve().parents[2]

MASTER_DATASETS_DIR = ROOT_DIR / "master_datasets"
STORAGE_DIR = ROOT_DIR / "storage"
LANGUAGE_CONFIG_FILE = STORAGE_DIR / "language_config.json"


class ProjectCreateRequest(BaseModel):
    """
    Request body for creating or opening a language dataset project.

    application_type:
        speech_to_text, text_to_speech, or speech_to_speech.

    language:
        Selected language name, for example Hindi, Bhojpuri, Khortha.

    speaker_name:
        Name of the person recording the samples.
    """

    application_type: str
    language: str
    speaker_name: str


def slugify(text: str):
    """
    Converts text into a safe folder name.

    Example:
        Hindi -> hindi
        Bhojpuri -> bhojpuri
        W2V-BERT -> w2v-bert
    """

    text = text.strip().lower()
    text = re.sub(r"\s+", "_", text)
    text = re.sub(r"[^a-zA-Z0-9_\-]", "", text)

    if not text:
        text = "language"

    return text


def safe_read_json(file_path: Path, default_value):
    """
    Safely reads a JSON file.

    This prevents backend crash when:
    - file does not exist
    - file is empty
    - file contains invalid JSON
    """

    if not file_path.exists():
        return default_value

    try:
        content = file_path.read_text(encoding="utf-8").strip()

        if not content:
            return default_value

        return json.loads(content)

    except Exception:
        return default_value


def safe_write_json(file_path: Path, data):
    """
    Safely writes Python data into a JSON file.
    """

    file_path.parent.mkdir(parents=True, exist_ok=True)

    file_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )


def get_language_metadata(language: str):
    """
    Gets script and language family information for selected language.

    Example:
        Hindi -> Devanagari, Indo-Aryan
        Bhojpuri -> Devanagari, Indo-Aryan
        Tamil -> Tamil, Dravidian
    """

    STORAGE_DIR.mkdir(parents=True, exist_ok=True)

    if not LANGUAGE_CONFIG_FILE.exists():
        default_config = {
            "Hindi": {
                "script": "Devanagari",
                "language_family": "Indo-Aryan"
            },
            "Magahi": {
                "script": "Devanagari",
                "language_family": "Indo-Aryan"
            },
            "Bhojpuri": {
                "script": "Devanagari",
                "language_family": "Indo-Aryan"
            },
            "Khortha": {
                "script": "Latin",
                "language_family": "Indo-Aryan"
            },
            "Maithili": {
                "script": "Devanagari",
                "language_family": "Indo-Aryan"
            },
            "Sanskrit": {
                "script": "Devanagari",
                "language_family": "Indo-Aryan"
            },
            "English": {
                "script": "Latin",
                "language_family": "Germanic"
            },
            "Tamil": {
                "script": "Tamil",
                "language_family": "Dravidian"
            },
            "Malayalam": {
                "script": "Malayalam",
                "language_family": "Dravidian"
            },
            "Telugu": {
                "script": "Telugu",
                "language_family": "Dravidian"
            },
            "Kannada": {
                "script": "Kannada",
                "language_family": "Dravidian"
            }
        }

        safe_write_json(LANGUAGE_CONFIG_FILE, default_config)

    config = safe_read_json(LANGUAGE_CONFIG_FILE, {})

    language_data = config.get(language, {})

    return {
        "script": language_data.get("script", "Unknown"),
        "language_family": language_data.get("language_family", "Unknown")
    }


@router.post("/create")
def create_project(request: ProjectCreateRequest):
    """
    Creates or opens a language project.

    Important:
        Same language always uses the same master dataset folder.

    Example:
        Hindi -> master_datasets/hindi/
        Bhojpuri -> master_datasets/bhojpuri/
        Khortha -> master_datasets/khortha/
    """

    language_slug = slugify(request.language)

    project_id = language_slug
    project_dir = MASTER_DATASETS_DIR / project_id
    audio_dir = project_dir / "audio"

    project_dir.mkdir(parents=True, exist_ok=True)
    audio_dir.mkdir(parents=True, exist_ok=True)

    metadata_file = project_dir / "metadata.json"
    samples_file = project_dir / "samples.json"
    used_sentences_file = project_dir / "used_sentences.json"

    language_metadata = get_language_metadata(request.language)

    script = language_metadata["script"]
    language_family = language_metadata["language_family"]

    metadata = safe_read_json(metadata_file, {})
    samples = safe_read_json(samples_file, [])
    used_sentences = safe_read_json(used_sentences_file, [])

    if not isinstance(metadata, dict):
        metadata = {}

    if not isinstance(samples, list):
        samples = []

    if not isinstance(used_sentences, list):
        used_sentences = []

    metadata.setdefault("project_id", project_id)
    metadata.setdefault("language", request.language)
    metadata.setdefault("script", script)
    metadata.setdefault("language_family", language_family)
    metadata.setdefault("application_types", [])
    metadata.setdefault("speakers", [])
    metadata.setdefault("created_at", datetime.now().isoformat())
    metadata.setdefault("total_samples", 0)

    metadata["project_id"] = project_id
    metadata["language"] = request.language
    metadata["script"] = script
    metadata["language_family"] = language_family

    if request.application_type not in metadata["application_types"]:
        metadata["application_types"].append(request.application_type)

    if request.speaker_name not in metadata["speakers"]:
        metadata["speakers"].append(request.speaker_name)

    metadata["total_samples"] = len(samples)
    metadata["updated_at"] = datetime.now().isoformat()

    safe_write_json(metadata_file, metadata)
    safe_write_json(samples_file, samples)
    safe_write_json(used_sentences_file, used_sentences)

    return {
        "message": "Project created successfully",
        "project": metadata
    }


@router.get("/{project_id}")
def get_project(project_id: str):
    """
    Reads one project by project id.

    Example:
        /projects/hindi
        /projects/bhojpuri
    """

    project_slug = slugify(project_id)
    project_dir = MASTER_DATASETS_DIR / project_slug

    metadata_file = project_dir / "metadata.json"
    samples_file = project_dir / "samples.json"

    if not metadata_file.exists():
        return {
            "exists": False,
            "message": "Project not found"
        }

    metadata = safe_read_json(metadata_file, {})
    samples = safe_read_json(samples_file, [])

    return {
        "exists": True,
        "metadata": metadata,
        "samples": samples
    }