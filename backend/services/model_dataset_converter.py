from pathlib import Path
import csv
import json
import shutil
import re


ROOT_DIR = Path(__file__).resolve().parents[2]

NORMAL_DIR = ROOT_DIR / "normal_datasets"
CONVERTED_DIR = ROOT_DIR / "converted_datasets"


def slugify(text: str):
    """
    Convert text into a safe folder name.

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
    Read normal dataset manifest.csv.

    Example:
        normal_datasets/hindi/speech_to_text/manifest.csv
    """
    with csv_path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        return list(reader)


def write_csv(csv_path: Path, fieldnames: list, rows: list):
    """
    Write rows into a CSV file.
    """
    csv_path.parent.mkdir(parents=True, exist_ok=True)

    with csv_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()

        for row in rows:
            writer.writerow(row)


def write_jsonl(jsonl_path: Path, rows: list):
    """
    Write rows into a JSONL file.

    Used for NeMo-style ASR manifest.
    """
    jsonl_path.parent.mkdir(parents=True, exist_ok=True)

    with jsonl_path.open("w", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")


def split_train_valid_test(rows: list):
    """
    Split dataset into train, valid, and test.

    For small data:
        3 samples -> 1 train, 1 valid, 1 test

    For larger data:
        around 80% train, 10% valid, 10% test
    """
    rows = sorted(rows, key=lambda item: item.get("sample_id", ""))
    total = len(rows)

    if total == 0:
        return [], [], []

    if total == 1:
        return rows, [], []

    if total == 2:
        return rows[:1], rows[1:], []

    valid_count = max(1, round(total * 0.1))
    test_count = max(1, round(total * 0.1))
    train_count = total - valid_count - test_count

    if train_count < 1:
        train_count = 1

    train_rows = rows[:train_count]
    valid_rows = rows[train_count:train_count + valid_count]
    test_rows = rows[train_count + valid_count:]

    return train_rows, valid_rows, test_rows


def get_selected_manifest(language: str, application_type: str):
    """
    Get manifest path for selected language.

    Example:
        Hindi + speech_to_text
        -> normal_datasets/hindi/speech_to_text/manifest.csv
    """
    language_slug = slugify(language)

    return NORMAL_DIR / language_slug / application_type / "manifest.csv"


def collect_rows(language: str, application_type: str, conversion_scope: str):
    """
    Collect dataset rows based on conversion scope.

    conversion_scope options:
        language:
            only selected language

        script:
            all languages with same script, for example Devanagari

        language_family:
            all languages with same family, for example Indo-Aryan

        all:
            all normal datasets
    """
    selected_manifest = get_selected_manifest(language, application_type)

    if not selected_manifest.exists():
        return {
            "success": False,
            "message": "Normal dataset manifest.csv not found. Please normalize dataset first.",
            "expected_path": str(selected_manifest)
        }

    selected_rows = read_manifest_csv(selected_manifest)

    if len(selected_rows) == 0:
        return {
            "success": False,
            "message": "Selected manifest.csv is empty."
        }

    reference_row = selected_rows[0]
    reference_script = reference_row.get("script", "")
    reference_family = reference_row.get("language_family", "")

    manifest_files = list(NORMAL_DIR.glob(f"*/{application_type}/manifest.csv"))

    collected_rows = []

    for manifest_file in manifest_files:
        manifest_dir = manifest_file.parent
        rows = read_manifest_csv(manifest_file)

        for row in rows:
            include_row = False

            if conversion_scope == "language":
                include_row = row.get("language", "").lower() == language.lower()

            elif conversion_scope == "script":
                include_row = row.get("script", "") == reference_script

            elif conversion_scope == "language_family":
                include_row = row.get("language_family", "") == reference_family

            elif conversion_scope == "all":
                include_row = True

            else:
                include_row = row.get("language", "").lower() == language.lower()

            if include_row:
                source_audio = manifest_dir / row.get("audio_path", "")

                new_row = dict(row)
                new_row["_source_audio"] = str(source_audio)

                collected_rows.append(new_row)

    return {
        "success": True,
        "rows": collected_rows,
        "reference_row": reference_row
    }


def get_scope_folder(language: str, conversion_scope: str, reference_row: dict):
    """
    Create converted dataset folder name.

    Example:
        language_hindi
        script_devanagari
        family_indo-aryan
        all_languages
    """
    if conversion_scope == "language":
        return "language_" + slugify(language)

    if conversion_scope == "script":
        return "script_" + slugify(reference_row.get("script", "unknown"))

    if conversion_scope == "language_family":
        return "family_" + slugify(reference_row.get("language_family", "unknown"))

    if conversion_scope == "all":
        return "all_languages"

    return "language_" + slugify(language)


def copy_audio_files(rows: list, output_wavs_dir: Path):
    """
    Copy WAV files from normal_datasets into converted_datasets.

    Old path:
        normal_datasets/hindi/speech_to_text/wavs/sample.wav

    New path:
        converted_datasets/.../wavs/hindi_sample.wav
    """
    output_wavs_dir.mkdir(parents=True, exist_ok=True)

    copied_rows = []
    skipped_rows = []

    for row in rows:
        source_audio = Path(row.get("_source_audio", ""))

        if not source_audio.exists():
            skipped_rows.append({
                "sample_id": row.get("sample_id", ""),
                "reason": f"Audio file not found: {source_audio}"
            })
            continue

        language_slug = slugify(row.get("language", "unknown"))
        output_audio_name = f"{language_slug}_{source_audio.name}"
        output_audio = output_wavs_dir / output_audio_name

        shutil.copy2(source_audio, output_audio)

        new_row = dict(row)
        new_row["audio_path"] = f"wavs/{output_audio_name}"
        new_row.pop("_source_audio", None)

        copied_rows.append(new_row)

    return copied_rows, skipped_rows


def write_full_manifest(output_dir: Path, rows: list):
    """
    Write full_manifest.csv with all metadata.

    This is useful for debugging and future filtering.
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

    output_rows = []

    for row in rows:
        output_rows.append({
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

    write_csv(output_dir / "full_manifest.csv", fieldnames, output_rows)


def write_whisper_dataset(output_dir: Path, train_rows: list, valid_rows: list, test_rows: list):
    """
    Convert dataset into Whisper format.

    Output files:
        train.csv
        valid.csv
        test.csv

    Columns:
        audio
        sentence
        language
    """
    fieldnames = [
        "audio",
        "sentence",
        "language",
        "sample_id",
        "speaker_name"
    ]

    def convert(rows):
        output_rows = []

        for row in rows:
            output_rows.append({
                "audio": row["audio_path"],
                "sentence": row["text"],
                "language": row["language"],
                "sample_id": row["sample_id"],
                "speaker_name": row["speaker_name"]
            })

        return output_rows

    write_csv(output_dir / "train.csv", fieldnames, convert(train_rows))
    write_csv(output_dir / "valid.csv", fieldnames, convert(valid_rows))
    write_csv(output_dir / "test.csv", fieldnames, convert(test_rows))

def write_wav2vec_dataset(output_dir: Path, train_rows: list, valid_rows: list, test_rows: list):
    """
    Convert dataset into Wav2Vec2 / W2V-BERT required CSV format.

    Required output format:

        file_path,text
        D:\\path\\to\\audio.wav,transcript text

    Output files:
        train.csv
        valid.csv
        test.csv

    Columns:
        file_path
        text
    """

    fieldnames = [
        "file_path",
        "text"
    ]

    def convert(rows):
        converted_rows = []

        for row in rows:
            text = row.get("text", "").strip()

            if not text or text.lower() == "undefined":
                continue

            audio_relative_path = row.get("audio_path", "").strip()

            if not audio_relative_path:
                continue

            absolute_audio_path = output_dir / audio_relative_path

            converted_rows.append({
                "file_path": str(absolute_audio_path.resolve()),
                "text": text
            })

        return converted_rows

    write_csv(output_dir / "train.csv", fieldnames, convert(train_rows))
    write_csv(output_dir / "valid.csv", fieldnames, convert(valid_rows))
    write_csv(output_dir / "test.csv", fieldnames, convert(test_rows))

def write_nemo_dataset(output_dir: Path, train_rows: list, valid_rows: list, test_rows: list):
    """
    Convert dataset into NeMo ASR manifest format.

    Output files:
        train_manifest.jsonl
        valid_manifest.jsonl
        test_manifest.jsonl
    """
    def convert(rows):
        output_rows = []

        for row in rows:
            output_rows.append({
                "audio_filepath": row["audio_path"],
                "text": row["text"],
                "duration": None,
                "language": row["language"],
                "sample_id": row["sample_id"],
                "speaker_name": row["speaker_name"]
            })

        return output_rows

    write_jsonl(output_dir / "train_manifest.jsonl", convert(train_rows))
    write_jsonl(output_dir / "valid_manifest.jsonl", convert(valid_rows))
    write_jsonl(output_dir / "test_manifest.jsonl", convert(test_rows))


def write_tts_dataset(output_dir: Path, train_rows: list, valid_rows: list, test_rows: list):
    """
    Convert dataset into simple TTS metadata format.

    Output files:
        metadata_train.csv
        metadata_valid.csv
        metadata_test.csv

    Format:
        wavs/audio.wav|text|speaker_name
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


def convert_dataset_to_model_format(
    language: str,
    application_type: str,
    model_name: str,
    conversion_scope: str = "language"
):
    """
    Main function to convert normal dataset into model-specific format.

    Input:
        normal_datasets/<language>/<application_type>/manifest.csv

    Output:
        converted_datasets/<scope>/<application_type>/<model>/

    Example:
        normal_datasets/hindi/speech_to_text/manifest.csv

        converted_datasets/language_hindi/speech_to_text/whisper/
        converted_datasets/language_hindi/speech_to_text/w2v-bert/
        converted_datasets/script_devanagari/speech_to_text/w2v-bert/
    """
    collection = collect_rows(
        language=language,
        application_type=application_type,
        conversion_scope=conversion_scope
    )

    if not collection["success"]:
        return collection

    rows = collection["rows"]
    reference_row = collection["reference_row"]

    if len(rows) == 0:
        return {
            "success": False,
            "message": "No rows found for selected conversion scope."
        }

    scope_folder = get_scope_folder(
        language=language,
        conversion_scope=conversion_scope,
        reference_row=reference_row
    )

    model_folder = slugify(model_name)

    output_dir = (
        CONVERTED_DIR
        / scope_folder
        / application_type
        / model_folder
    )

    output_wavs_dir = output_dir / "wavs"

    copied_rows, skipped_rows = copy_audio_files(
        rows=rows,
        output_wavs_dir=output_wavs_dir
    )

    if len(copied_rows) == 0:
        return {
            "success": False,
            "message": "No audio files copied. Dataset conversion failed.",
            "skipped_rows": skipped_rows
        }

    train_rows, valid_rows, test_rows = split_train_valid_test(copied_rows)

    model_key = model_name.lower()

    if model_key == "whisper":
        write_whisper_dataset(output_dir, train_rows, valid_rows, test_rows)

    elif model_key in ["wav2vec2", "w2v-bert", "w2vbert"]:
        write_wav2vec_dataset(output_dir, train_rows, valid_rows, test_rows)

    elif model_key == "nemo":
        write_nemo_dataset(output_dir, train_rows, valid_rows, test_rows)

    elif model_key in ["xtts", "vits", "piper", "coqui tts"]:
        write_tts_dataset(output_dir, train_rows, valid_rows, test_rows)

    else:
        write_wav2vec_dataset(output_dir, train_rows, valid_rows, test_rows)

    write_full_manifest(output_dir, copied_rows)

    summary = {
        "success": True,
        "language": language,
        "application_type": application_type,
        "model_name": model_name,
        "conversion_scope": conversion_scope,
        "scope_folder": scope_folder,
        "total_rows": len(rows),
        "converted_rows": len(copied_rows),
        "skipped_rows": len(skipped_rows),
        "train_count": len(train_rows),
        "valid_count": len(valid_rows),
        "test_count": len(test_rows),
        "output_dir": str(output_dir),
        "wavs_dir": str(output_wavs_dir),
        "skipped_details": skipped_rows
    }

    summary_file = output_dir / "conversion_summary.json"

    summary_file.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    return {
        "success": True,
        "message": "Dataset converted into model-specific format successfully.",
        "summary": summary
    }