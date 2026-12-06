from pathlib import Path
import subprocess


def process_audio_to_wav(input_path: Path, output_path: Path):
    """
    Convert raw browser-recorded audio into a training-ready WAV file.

    Why this is needed:
    -------------------
    Browser recordings usually come in WEBM/OPUS format.
    Most AI speech models (Whisper, Wav2Vec2, XTTS, etc.)
    expect WAV format with specific configurations.

    This function standardizes audio into:
    - WAV format
    - Mono channel (1 channel)
    - 16kHz sample rate

    Parameters:
    -----------
    input_path : Path
        Path to raw uploaded audio file.

    output_path : Path
        Path where processed WAV file will be saved.

    Returns:
    --------
    Path
        Path of processed WAV file.

    Raises:
    -------
    RuntimeError
        If FFmpeg conversion fails.
    """

    # Create output directory if it does not exist
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # FFmpeg command:
    # -y   -> overwrite existing file
    # -ac 1 -> convert to mono
    # -ar 16000 -> convert sample rate to 16kHz
    command = [
        "ffmpeg",
        "-y",
        "-i", str(input_path),
        "-ac", "1",
        "-ar", "16000",
        str(output_path)
    ]

    # Execute conversion
    result = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    # If conversion fails, raise error
    if result.returncode != 0:
        raise RuntimeError(
            f"Audio conversion failed: {result.stderr}"
        )

    return output_path