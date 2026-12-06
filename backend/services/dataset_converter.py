from pydantic import BaseModel
from pathlib import Path
import csv
import json
import shutil
import hashlib
import re


ROOT_DIR = Path(__file__).resolve().parents[2]

NORMAL_DIR = ROOT_DIR / "normal_datasets"
CONVERTED_DIR = ROOT_DIR / "converted_datasets"


class ModelConvertRequest(BaseModel):
    """
    Request body for converting a normal dataset into a model-specific dataset.

    language:
        Selected language, for example Hindi, Bhojpuri, Magahi.

    application_type:
        Application type, for example speech_to_text, text_to_speech.

    model_name:
        Target model name, for example Whisper, Wav2Vec2, W2V-BERT, NeMo.

    conversion_scope:
        language         = only selected language
        script           = all languages with same script
        language_family  = all languages with same language family
        all              = all normal datasets
    """

    language: str
    application_type: str = "speech_to_text"
    model_name: str
    conversion_scope: str = "language"


def slugify(text: str):
    """
    Converts text into a safe folder name.

    Example:
        Hindi -> hindi
        W2V-BERT -> w2v-bert
        Indo-Aryan -> indo-aryan
    """

    text = text.strip().lower()
    text = re.sub(r"\s+", "_", text)
    text = re.sub(r"[^a-zA-Z0-9_\-]", "", text)

    if not text:
        text = "dataset"

    return text


def read_manifest_csv(csv_path: Path):
    """
    Reads normal dataset manifest.csv.

    Example input:
        normal_datasets/hindi/speech_to_text/manifest.csv
    """

    with csv_path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        return list(reader)


def write_csv_file(csv_path: Path, fieldnames: list, rows: list):
    """
    Writes a CSV file using given fieldnames.
    """

    csv_path.parent.mkdir(parents=True, exist_ok=True)

    with csv_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()

        for row in rows:
            writer.writerow(row)


def write_jsonl_file(jsonl_path: Path, rows: list):
    """
    Writes JSONL file.

    This is useful for NeMo-style ASR manifests.
    """

    jsonl_path.parent.mkdir(parents=True, exist_ok=True)

    with jsonl_path.open("w", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")


def split_rows(rows: list):
    """
    Splits rows into train, valid, and test.

    Split:
        80% train
        10% valid
        10% test

    It uses sample_id hash, so split remains stable every time.
    """

    train_rows = []
    valid_rows = []
    test_rows = []

    for row in rows:
        sample_id = row.get("sample_id", "")

        hash_value = int(
            hashlib.md5(sample_id.encode("utf-8")).hexdigest(),
            16
        )

        bucket = hash_value % 100

        if bucket < 80:
            train_rows.append(row)
        elif bucket < 90:
            valid_rows.append(row)
        else:
            test_rows.append(row)

    return train_rows, valid_rows, test_rows


def collect_rows_for_conversion(request: ModelConvertRequest):
    """
    Collects normal dataset rows based on conversion scope.

    language:
        only selected language

    script:
        all languages with same script

    language_family:
        all languages with same language family

    all:
        all normal datasets
    """

    language_slug = slugify(request.language)

    selected_manifest = (
        NORMAL_DIR
        / language_slug
        / request.application_type
        / "manifest.csv"
    )

    if not selected_manifest.exists():
        return {
            "success": False,
            "message": "Normal dataset manifest.csv not found. Please click Save All & Normalize first.",
            "expected_path": str(selected_manifest)
        }

    selected_rows = read_manifest_csv(selected_manifest)

    if len(selected_rows) == 0:
        return {
            "success": False,
            "message": "Selected normal dataset manifest.csv is empty."
        }

    reference_row = selected_rows[0]
    reference_script = reference_row.get("script", "")
    reference_family = reference_row.get("language_family", "")

    all_manifest_files = list(
        NORMAL_DIR.glob(f"*/{request.application_type}/manifest.csv")
    )

    collected_rows = []

    for manifest_file in all_manifest_files:
        manifest_dir = manifest_file.parent
        rows = read_manifest_csv(manifest_file)

        for row in rows:
            include_row = False

            if request.conversion_scope == "language":
                include_row = row.get("language", "").lower() == request.language.lower()

            elif request.conversion_scope == "script":
                include_row = row.get("script", "") == reference_script

            elif request.conversion_scope == "language_family":
                include_row = row.get("language_family", "") == reference_family

            elif request.conversion_scope == "all":
                include_row = True

            if include_row:
                audio_path = row.get("audio_path", "")
                source_audio_path = manifest_dir / audio_path

                row["_source_audio_path"] = str(source_audio_path)
                collected_rows.append(row)

    return {
        "success": True,
        "rows": collected_rows,
        "reference_row": reference_row
    }


def get_scope_folder_name(request: ModelConvertRequest, reference_row: dict):
    """
    Creates output folder name based on conversion scope.

    Examples:
        language_hindi
        script_devanagari
        family_indo-aryan
        all_languages
    """

    if request.conversion_scope == "language":
        return "language_" + slugify(request.language)

    if request.conversion_scope == "script":
        return "script_" + slugify(reference_row.get("script", "unknown"))

    if request.conversion_scope == "language_family":
        return "family_" + slugify(reference_row.get("language_family", "unknown"))

    if request.conversion_scope == "all":
        return "all_languages"

    return "language_" + slugify(request.language)


def copy_wav_files(rows: list, output_wavs_dir: Path):
    """
    Copies WAV files from normal_datasets into converted_datasets.

    It also updates audio_path in each row to:
        wavs/<file_name>.wav
    """

    output_wavs_dir.mkdir(parents=True, exist_ok=True)

    copied_rows = []
    skipped_audio = []

    for row in rows:
        source_audio_path = Path(row.get("_source_audio_path", ""))

        if not source_audio_path.exists():
            skipped_audio.append({
                "sample_id": row.get("sample_id", ""),
                "reason": f"Audio file not found: {source_audio_path}"
            })
            continue

        language_slug = slugify(row.get("language", "unknown"))
        output_audio_name = f"{language_slug}_{source_audio_path.name}"
        output_audio_path = output_wavs_dir / output_audio_name

        shutil.copy2(source_audio_path, output_audio_path)

        new_row = dict(row)
        new_row["audio_path"] = f"wavs/{output_audio_name}"
        new_row.pop("_source_audio_path", None)

        copied_rows.append(new_row)

    return copied_rows, skipped_audio


def write_whisper_format(output_dir: Path, train_rows: list, valid_rows: list, test_rows: list):
    """
    Writes Whisper-style dataset files.

    Output:
        train.csv
        valid.csv
        test.csv

    Columns:
        audio
        sentence
        language
        sample_id
        speaker_name
    """

    fieldnames = [
        "audio",
        "sentence",
        "language",
        "sample_id",
        "speaker_name"
    ]

    def convert_rows(rows):
        converted_rows = []

        for row in rows:
            converted_rows.append({
                "audio": row["audio_path"],
                "sentence": row["text"],
                "language": row["language"],
                "sample_id": row["sample_id"],
                "speaker_name": row["speaker_name"]
            })

        return converted_rows

    write_csv_file(output_dir / "train.csv", fieldnames, convert_rows(train_rows))
    write_csv_file(output_dir / "valid.csv", fieldnames, convert_rows(valid_rows))
    write_csv_file(output_dir / "test.csv", fieldnames, convert_rows(test_rows))


def write_wav2vec_format(output_dir: Path, train_rows: list, valid_rows: list, test_rows: list):
    """
    Writes Wav2Vec2 / W2V-BERT style dataset files.

    Output:
        train.csv
        valid.csv
        test.csv

    Columns:
        path
        sentence
        language
        sample_id
        speaker_name
    """

    fieldnames = [
        "path",
        "sentence",
        "language",
        "sample_id",
        "speaker_name"
    ]

    def convert_rows(rows):
        converted_rows = []

        for row in rows:
            converted_rows.append({
                "path": row["audio_path"],
                "sentence": row["text"],
                "language": row["language"],
                "sample_id": row["sample_id"],
                "speaker_name": row["speaker_name"]
            })

        return converted_rows

    write_csv_file(output_dir / "train.csv", fieldnames, convert_rows(train_rows))
    write_csv_file(output_dir / "valid.csv", fieldnames, convert_rows(valid_rows))
    write_csv_file(output_dir / "test.csv", fieldnames, convert_rows(test_rows))


def write_nemo_format(output_dir: Path, train_rows: list, valid_rows: list, test_rows: list):
    """
    Writes NeMo ASR manifest dataset.

    Output:
        train_manifest.jsonl
        valid_manifest.jsonl
        test_manifest.jsonl
    """

    def convert_rows(rows):
        converted_rows = []

        for row in rows:
            converted_rows.append({
                "audio_filepath": row["audio_path"],
                "text": row["text"],
                "duration": None,
                "language": row["language"],
                "sample_id": row["sample_id"],
                "speaker_name": row["speaker_name"]
            })

        return converted_rows

    write_jsonl_file(output_dir / "train_manifest.jsonl", convert_rows(train_rows))
    write_jsonl_file(output_dir / "valid_manifest.jsonl", convert_rows(valid_rows))
    write_jsonl_file(output_dir / "test_manifest.jsonl", convert_rows(test_rows))


def write_tts_format(output_dir: Path, train_rows: list, valid_rows: list, test_rows: list):
    """
    Writes simple TTS metadata format.

    Output:
        metadata_train.csv
        metadata_valid.csv
        metadata_test.csv

    Format:
        audio_path|text|speaker_name
    """

    def write_pipe_file(file_path: Path, rows: list):
        file_path.parent.mkdir(parents=True, exist_ok=True)

        with file_path.open("w", encoding="utf-8") as file:
            for row in rows:
                line = f"{row['audio_path']}|{row['text']}|{row['speaker_name']}"
                file.write(line + "\n")

    write_pipe_file(output_dir / "metadata_train.csv", train_rows)
    write_pipe_file(output_dir / "metadata_valid.csv", valid_rows)
    write_pipe_file(output_dir / "metadata_test.csv", test_rows)


def write_full_manifest(output_dir: Path, rows: list):
    """
    Writes full_manifest.csv for debugging and future filtering.

    This keeps all metadata after model conversion.
    """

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

    clean_rows = []

    for row in rows:
        clean_rows.append({
            "sample_id": row.get("sample_id", ""),
            "sentence_id": row.get("sentence_id", ""),
            "audio_path": row.get("audio_path", ""),
            "text": row.get("text", ""),
            "language": row.get("language", ""),
            "script": row.get("script", ""),
            "language_family": row.get("language_family", ""),
            "speaker_name": row.get("speaker_name", ""),
            "gender_tag": row.get("gender_tag", ""),
            "prosody_tag": row.get("prosody_tag", ""),
            "speed_tag": row.get("speed_tag", ""),
            "voice_style_tag": row.get("voice_style_tag", "")
        })

    write_csv_file(output_dir / "full_manifest.csv", fieldnames, clean_rows)


def convert_model_dataset_service(request: ModelConvertRequest):
    """
    Main service function for model dataset conversion.

    Input:
        normal_datasets/<language>/<application_type>/manifest.csv

    Output:
        converted_datasets/<scope>/<application_type>/<model_name>/

    Supported models:
        Whisper
        Wav2Vec2
        W2V-BERT
        NeMo
        XTTS
        VITS
        Piper
        Coqui TTS
    """

    collection_result = collect_rows_for_conversion(request)

    if not collection_result["success"]:
        return collection_result

    rows = collection_result["rows"]
    reference_row = collection_result["reference_row"]

    if len(rows) == 0:
        return {
            "success": False,
            "message": "No rows found for selected conversion scope."
        }

    scope_folder = get_scope_folder_name(request, reference_row)
    model_folder = slugify(request.model_name)

    output_dir = (
        CONVERTED_DIR
        / scope_folder
        / request.application_type
        / model_folder
    )

    output_wavs_dir = output_dir / "wavs"

    copied_rows, skipped_audio = copy_wav_files(rows, output_wavs_dir)

    if len(copied_rows) == 0:
        return {
            "success": False,
            "message": "No audio files copied. Dataset conversion failed.",
            "skipped_audio": skipped_audio
        }

    train_rows, valid_rows, test_rows = split_rows(copied_rows)

    model_name = request.model_name.lower()

    if model_name == "whisper":
        write_whisper_format(output_dir, train_rows, valid_rows, test_rows)

    elif model_name in ["wav2vec2", "w2v-bert", "w2vbert"]:
        write_wav2vec_format(output_dir, train_rows, valid_rows, test_rows)

    elif model_name == "nemo":
        write_nemo_format(output_dir, train_rows, valid_rows, test_rows)

    elif model_name in ["xtts", "vits", "piper", "coqui tts"]:
        write_tts_format(output_dir, train_rows, valid_rows, test_rows)

    else:
        write_wav2vec_format(output_dir, train_rows, valid_rows, test_rows)

    write_full_manifest(output_dir, copied_rows)

    summary = {
        "success": True,
        "language": request.language,
        "application_type": request.application_type,
        "model_name": request.model_name,
        "conversion_scope": request.conversion_scope,
        "scope_folder": scope_folder,
        "total_rows": len(rows),
        "copied_audio_files": len(copied_rows),
        "skipped_audio_files": len(skipped_audio),
        "train_count": len(train_rows),
        "valid_count": len(valid_rows),
        "test_count": len(test_rows),
        "output_dir": str(output_dir),
        "wavs_dir": str(output_wavs_dir),
        "skipped_audio": skipped_audio
    }

    summary_file = output_dir / "conversion_summary.json"

    summary_file.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    return {
        "success": True,
        "message": "Dataset converted into model format successfully",
        "summary": summary
    }