from fastapi import APIRouter
from pydantic import BaseModel
from pathlib import Path
import json
import csv
import re
import subprocess
import shutil
import os
import glob


router = APIRouter()

ROOT_DIR = Path(__file__).resolve().parents[2]

MASTER_DIR = ROOT_DIR / "master_datasets"
NORMAL_DIR = ROOT_DIR / "normal_datasets"


class NormalizeRequest(BaseModel):
    """
    Request body for normalizing a full language dataset.

    language:
        Language selected by the user, for example Hindi, Bhojpuri, Magahi.

    application_type:
        Application selected by the user.
        Example: speech_to_text, text_to_speech, speech_to_speech.
    """
    language: str
    application_type: str = "speech_to_text"


def slugify(text: str):
    """
    Converts a text value into safe folder name.

    Example:
        Bhojpuri -> bhojpuri
        Hindi -> hindi
    """
    text = text.strip().lower()
    text = re.sub(r"\s+", "_", text)
    text = re.sub(r"[^a-zA-Z0-9_\-]", "", text)

    if not text:
        text = "dataset"

    return text


def clean_text(text: str):
    """
    Cleans transcript text before creating the normal dataset.

    This function:
    - removes extra spaces
    - fixes punctuation spacing
    - keeps original language characters unchanged
    """
    text = text.strip()
    text = re.sub(r"\s+", " ", text)

    text = text.replace(" ।", "।")
    text = text.replace(" ,", ",")
    text = text.replace(" .", ".")
    text = text.replace(" ?", "?")
    text = text.replace(" !", "!")
    text = text.replace(" :", ":")
    text = text.replace(" ;", ";")

    return text


def get_sample_rate(application_type: str):
    """
    Returns target WAV sample rate.

    ASR models usually use 16000 Hz.
    TTS and speech-to-speech commonly use 24000 Hz.
    """
    if application_type == "speech_to_text":
        return 16000

    if application_type == "text_to_speech":
        return 24000

    if application_type == "speech_to_speech":
        return 24000

    return 16000


def find_ffmpeg():
    """
    Finds FFmpeg executable.

    Search order:
    1. System PATH
    2. imageio-ffmpeg Python package
    3. Winget Links folder
    4. Winget Packages folder
    """
    ffmpeg_path = shutil.which("ffmpeg")

    if ffmpeg_path:
        return ffmpeg_path

    try:
        import imageio_ffmpeg
        ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()

        if ffmpeg_path and Path(ffmpeg_path).exists():
            return ffmpeg_path
    except Exception:
        pass

    user_profile = os.environ.get("USERPROFILE", "")

    if user_profile:
        winget_link = (
            Path(user_profile)
            / "AppData"
            / "Local"
            / "Microsoft"
            / "WinGet"
            / "Links"
            / "ffmpeg.exe"
        )

        if winget_link.exists():
            return str(winget_link)

    local_app_data = os.environ.get("LOCALAPPDATA", "")

    if local_app_data:
        search_pattern = str(
            Path(local_app_data)
            / "Microsoft"
            / "WinGet"
            / "Packages"
            / "**"
            / "ffmpeg.exe"
        )

        matches = glob.glob(search_pattern, recursive=True)

        if matches:
            return matches[0]

    return None


def convert_audio_to_wav(input_audio: Path, output_audio: Path, sample_rate: int):
    """
    Converts one audio file into WAV format.

    Input:
        master_datasets/hindi/audio/sample.webm

    Output:
        normal_datasets/hindi/speech_to_text/wavs/sample.wav
    """
    output_audio.parent.mkdir(parents=True, exist_ok=True)

    ffmpeg_path = find_ffmpeg()

    if not ffmpeg_path:
        raise RuntimeError("FFmpeg not found. Run: pip install imageio-ffmpeg")

    command = [
        ffmpeg_path,
        "-y",
        "-i", str(input_audio),
        "-ac", "1",
        "-ar", str(sample_rate),
        "-acodec", "pcm_s16le",
        str(output_audio)
    ]

    result = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    if result.returncode != 0:
        raise RuntimeError(result.stderr)

    return output_audio


def safe_read_json(file_path: Path, default_value):
    """
    Safely reads a JSON file.

    This prevents backend crash when JSON file is empty or broken.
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


def write_manifest_csv(csv_path: Path, rows: list):
    """
    Writes common normal dataset metadata into manifest.csv.

    This CSV is the clean common dataset.
    Model-specific conversion will happen in another file.
    """
    csv_path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "sample_id",
        "sentence_id",
        "audio_path",
        "text",
        "language",
        "script",
        "language_family",
        "speaker_name",
        "gender_tag",
        "prosody_tag",
        "speed_tag",
        "voice_style_tag"
    ]

    with csv_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()

        for row in rows:
            writer.writerow(row)


@router.get("/ffmpeg-check")
def ffmpeg_check():
    """
    Checks whether backend can find FFmpeg.
    """
    ffmpeg_path = find_ffmpeg()

    return {
        "ffmpeg_found": ffmpeg_path is not None,
        "ffmpeg_path": ffmpeg_path
    }


@router.post("/normalize")
def normalize_dataset(request: NormalizeRequest):
    """
    Normalizes the full master dataset.

    This route:
    1. Reads master_datasets/<language>/samples.json
    2. Cleans transcript text
    3. Converts audio to WAV
    4. Saves normal dataset into normal_datasets/
    """
    language_slug = slugify(request.language)

    master_language_dir = MASTER_DIR / language_slug
    samples_file = master_language_dir / "samples.json"

    if not samples_file.exists():
        return {
            "success": False,
            "message": "samples.json not found",
            "expected_path": str(samples_file)
        }

    samples = safe_read_json(samples_file, [])

    if not isinstance(samples, list):
        return {
            "success": False,
            "message": "samples.json should contain a list."
        }

    if len(samples) == 0:
        return {
            "success": False,
            "message": "No samples found in samples.json"
        }

    sample_rate = get_sample_rate(request.application_type)

    output_dir = NORMAL_DIR / language_slug / request.application_type
    wavs_dir = output_dir / "wavs"

    clean_rows = []
    skipped = []

    for sample in samples:
        sample_id = sample.get("sample_id", "")
        sentence_id = sample.get("sentence_id", "")
        text = sample.get("text", "")
        audio_path = sample.get("audio_path", "")

        if not sample_id:
            skipped.append({
                "sample_id": sample_id,
                "reason": "sample_id missing"
            })
            continue

        if not text:
            skipped.append({
                "sample_id": sample_id,
                "reason": "text missing"
            })
            continue

        if str(text).lower() == "undefined":
            skipped.append({
                "sample_id": sample_id,
                "reason": "text is undefined"
            })
            continue

        if not audio_path:
            skipped.append({
                "sample_id": sample_id,
                "reason": "audio_path missing"
            })
            continue

        input_audio = master_language_dir / audio_path

        if not input_audio.exists():
            skipped.append({
                "sample_id": sample_id,
                "reason": f"audio file not found: {input_audio}"
            })
            continue

        cleaned_text = clean_text(text)

        output_audio_name = f"{sample_id}.wav"
        output_audio = wavs_dir / output_audio_name

        try:
            convert_audio_to_wav(
                input_audio=input_audio,
                output_audio=output_audio,
                sample_rate=sample_rate
            )
        except Exception as error:
            skipped.append({
                "sample_id": sample_id,
                "reason": str(error)
            })
            continue

        clean_row = {
            "sample_id": sample_id,
            "sentence_id": sentence_id,
            "audio_path": f"wavs/{output_audio_name}",
            "text": cleaned_text,
            "language": sample.get("language", request.language),
            "script": sample.get("script", "Unknown"),
            "language_family": sample.get("language_family", "Unknown"),
            "speaker_name": sample.get("speaker_name", "Unknown"),
            "gender_tag": sample.get("gender_tag", "unknown"),
            "prosody_tag": sample.get("prosody_tag", "neutral"),
            "speed_tag": sample.get("speed_tag", "normal_speed"),
            "voice_style_tag": sample.get("voice_style_tag", "natural")
        }

        clean_rows.append(clean_row)

    output_dir.mkdir(parents=True, exist_ok=True)

    samples_clean_file = output_dir / "samples_clean.json"
    manifest_file = output_dir / "manifest.csv"
    summary_file = output_dir / "normalization_summary.json"

    samples_clean_file.write_text(
        json.dumps(clean_rows, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    write_manifest_csv(manifest_file, clean_rows)

    summary = {
        "success": True,
        "language": request.language,
        "application_type": request.application_type,
        "sample_rate": sample_rate,
        "audio_format": "wav",
        "audio_channel": "mono",
        "total_master_samples": len(samples),
        "processed_samples": len(clean_rows),
        "skipped_samples": len(skipped),
        "output_dir": str(output_dir),
        "samples_clean_json": str(samples_clean_file),
        "manifest_csv": str(manifest_file),
        "wavs_dir": str(wavs_dir),
        "ffmpeg_path": find_ffmpeg(),
        "skipped": skipped
    }

    summary_file.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    return {
        "success": True,
        "message": "Dataset normalized successfully",
        "summary": summary
    }