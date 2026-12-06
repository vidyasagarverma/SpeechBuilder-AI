"""
audio_routes.py

This file handles saving recorded audio samples from the frontend.

Main responsibility:
--------------------
When a user records one sentence and clicks "Next Sentence" or "Save",
the frontend sends the audio file to this route.

This route then:
1. Receives raw browser audio, usually WEBM format.
2. Saves raw audio inside project raw_audio folder.
3. Converts raw audio into training-ready WAV format.
4. Saves processed WAV inside project audio folder.
5. Updates samples.csv with audio path + text + language.
6. Updates metadata.json with total sample count.

Folder output example:
----------------------
master_datasets/
└── project_123/
    ├── raw_audio/
    │   └── raw_001.webm
    ├── audio/
    │   └── sample_001.wav
    ├── samples.csv
    └── metadata.json
"""

from pathlib import Path
import csv
import json
import shutil
from datetime import datetime

from fastapi import APIRouter, UploadFile, File, Form, HTTPException

from services.audio_processor import process_audio_to_wav


router = APIRouter()

# Root project directory:
# backend/routes/audio_routes.py -> parents[2] = ai-model-builder/
ROOT_DIR = Path(__file__).resolve().parents[2]

# Main dataset storage folder
MASTER_DATASETS_DIR = ROOT_DIR / "master_datasets"


def get_project_dir(project_id: str) -> Path:
    """
    Get the folder path for a specific dataset project.

    Parameters:
    -----------
    project_id : str
        Unique project ID generated when user creates a dataset project.

    Returns:
    --------
    Path
        Full path to the project dataset folder.

    Example:
    --------
    master_datasets/project_123
    """

    return MASTER_DATASETS_DIR / project_id


def get_next_sample_number(processed_audio_dir: Path) -> int:
    """
    Find the next sample number for a project.

    Why this is needed:
    -------------------
    Every saved audio sample should get a unique number:
    sample_001.wav
    sample_002.wav
    sample_003.wav

    This function checks how many processed WAV files already exist
    and returns the next number.

    Parameters:
    -----------
    processed_audio_dir : Path
        Folder where processed WAV files are stored.

    Returns:
    --------
    int
        Next sample number.
    """

    existing_files = list(processed_audio_dir.glob("sample_*.wav"))
    return len(existing_files) + 1


def ensure_project_files(project_dir: Path, project_id: str, language: str) -> None:
    """
    Make sure required project files exist.

    This function creates:
    - project folder
    - metadata.json if missing
    - samples.csv if missing

    This is useful because contributors may open a shared link and start
    recording directly. The backend should safely prepare required files.

    Parameters:
    -----------
    project_dir : Path
        Folder of the project.

    project_id : str
        Unique project ID.

    language : str
        Selected language for this project.

    Returns:
    --------
    None
    """

    project_dir.mkdir(parents=True, exist_ok=True)

    metadata_file = project_dir / "metadata.json"
    samples_csv = project_dir / "samples.csv"

    if not metadata_file.exists():
        metadata = {
            "project_id": project_id,
            "language": language,
            "created_at": datetime.now().isoformat(),
            "total_samples": 0,
            "status": "collecting"
        }

        metadata_file.write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )

    if not samples_csv.exists():
        with samples_csv.open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file)
            writer.writerow([
                "sample_number",
                "processed_audio_path",
                "raw_audio_path",
                "text",
                "language",
                "created_at"
            ])


def update_metadata(project_dir: Path, total_samples: int) -> None:
    """
    Update metadata.json after a new sample is saved.

    Parameters:
    -----------
    project_dir : Path
        Folder of the current project.

    total_samples : int
        Total number of processed audio samples after saving new sample.

    Returns:
    --------
    None
    """

    metadata_file = project_dir / "metadata.json"

    metadata = {}

    if metadata_file.exists():
        metadata = json.loads(metadata_file.read_text(encoding="utf-8"))

    metadata["total_samples"] = total_samples
    metadata["last_updated_at"] = datetime.now().isoformat()

    metadata_file.write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )


def append_sample_to_csv(
    project_dir: Path,
    sample_number: int,
    processed_audio_path: str,
    raw_audio_path: str,
    text: str,
    language: str
) -> None:
    """
    Add one saved sample entry into samples.csv.

    Parameters:
    -----------
    project_dir : Path
        Folder of the current project.

    sample_number : int
        Number of the current sample.

    processed_audio_path : str
        Relative path of processed WAV file.

    raw_audio_path : str
        Relative path of original browser recording.

    text : str
        Sentence spoken by the user.

    language : str
        Language of the sample.

    Returns:
    --------
    None
    """

    samples_csv = project_dir / "samples.csv"

    with samples_csv.open("a", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)

        writer.writerow([
            sample_number,
            processed_audio_path,
            raw_audio_path,
            text,
            language,
            datetime.now().isoformat()
        ])


@router.post("/save")
async def save_audio_sample(
    project_id: str = Form(...),
    text: str = Form(...),
    language: str = Form(...),
    audio: UploadFile = File(...)
):
    """
    Save and automatically process one recorded audio sample.

    Frontend usage:
    ---------------
    This endpoint should be called immediately after the user completes
    recording one sentence.

    Workflow:
    ---------
    1. Receive WEBM audio file from frontend.
    2. Save original audio to raw_audio folder.
    3. Convert audio to WAV using FFmpeg.
    4. Save WAV file to audio folder.
    5. Add record to samples.csv.
    6. Update metadata.json.
    7. Return saved file paths to frontend.

    Parameters:
    -----------
    project_id : str
        Current dataset project ID.

    text : str
        Text sentence that speaker recorded.

    language : str
        Language selected for the project.

    audio : UploadFile
        Raw audio file uploaded from browser.

    Returns:
    --------
    dict
        Information about saved and processed audio.

    Raises:
    -------
    HTTPException
        If text is empty, audio is missing, or audio conversion fails.
    """

    if not text.strip():
        raise HTTPException(
            status_code=400,
            detail="Text cannot be empty."
        )

    if audio is None:
        raise HTTPException(
            status_code=400,
            detail="Audio file is required."
        )

    project_dir = get_project_dir(project_id)

    raw_audio_dir = project_dir / "raw_audio"
    processed_audio_dir = project_dir / "audio"

    raw_audio_dir.mkdir(parents=True, exist_ok=True)
    processed_audio_dir.mkdir(parents=True, exist_ok=True)

    ensure_project_files(
        project_dir=project_dir,
        project_id=project_id,
        language=language
    )

    sample_number = get_next_sample_number(processed_audio_dir)

    raw_filename = f"raw_{sample_number:03d}.webm"
    wav_filename = f"sample_{sample_number:03d}.wav"

    raw_audio_path = raw_audio_dir / raw_filename
    processed_audio_path = processed_audio_dir / wav_filename

    try:
        # Save original uploaded browser recording
        with raw_audio_path.open("wb") as buffer:
            shutil.copyfileobj(audio.file, buffer)

        # Convert browser audio into model-ready WAV
        process_audio_to_wav(
            input_path=raw_audio_path,
            output_path=processed_audio_path
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to save or process audio: {str(error)}"
        )

    relative_raw_path = f"raw_audio/{raw_filename}"
    relative_processed_path = f"audio/{wav_filename}"

    append_sample_to_csv(
        project_dir=project_dir,
        sample_number=sample_number,
        processed_audio_path=relative_processed_path,
        raw_audio_path=relative_raw_path,
        text=text.strip(),
        language=language
    )

    update_metadata(
        project_dir=project_dir,
        total_samples=sample_number
    )

    return {
        "message": "Audio saved and processed automatically",
        "project_id": project_id,
        "sample_number": sample_number,
        "raw_audio_path": relative_raw_path,
        "processed_audio_path": relative_processed_path,
        "text": text.strip(),
        "language": language
    }


@router.get("/{project_id}/samples")
def get_audio_samples(project_id: str):
    """
    Return all saved audio samples for a project.

    Purpose:
    --------
    The frontend can use this endpoint to show saved dataset records.

    Parameters:
    -----------
    project_id : str
        Current dataset project ID.

    Returns:
    --------
    dict
        Project ID and list of saved samples.
    """

    project_dir = get_project_dir(project_id)
    samples_csv = project_dir / "samples.csv"

    if not samples_csv.exists():
        return {
            "project_id": project_id,
            "samples": []
        }

    samples = []

    with samples_csv.open("r", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            samples.append(row)

    return {
        "project_id": project_id,
        "total_samples": len(samples),
        "samples": samples
    }