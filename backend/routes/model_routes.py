from fastapi import APIRouter

router = APIRouter()

MODEL_REGISTRY = {
    "speech_to_text": [
        {
            "id": "whisper",
            "name": "Whisper",
            "worker_folder": "workers/whisper_worker",
            "conda_env": "whisper_env",
            "status": "available",
            "gpu": "8GB+ recommended"
        },
        {
            "id": "wav2vec2",
            "name": "Wav2Vec2",
            "worker_folder": "workers/wav2vec2_worker",
            "conda_env": "wav2vec2_env",
            "status": "planned",
            "gpu": "8GB+ recommended"
        }
    ],

    "text_to_speech": [
        {
            "id": "xtts",
            "name": "XTTS",
            "worker_folder": "workers/xtts_worker",
            "conda_env": "xtts_env",
            "status": "planned",
            "gpu": "12GB+ recommended"
        },
        {
            "id": "vits",
            "name": "VITS",
            "worker_folder": "workers/vits_worker",
            "conda_env": "vits_env",
            "status": "planned",
            "gpu": "8GB+ recommended"
        }
    ],

    "speech_to_speech": [
        {
            "id": "seamlessm4t",
            "name": "SeamlessM4T",
            "worker_folder": "workers/seamless_worker",
            "conda_env": "seamless_env",
            "status": "planned",
            "gpu": "16GB+ recommended"
        }
    ]
}


@router.get("/{application_type}")
def get_models(application_type: str):
    return {
        "application_type": application_type,
        "models": MODEL_REGISTRY.get(application_type, [])
    }