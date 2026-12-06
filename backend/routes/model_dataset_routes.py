from fastapi import APIRouter
from pydantic import BaseModel

from services.model_dataset_converter import convert_dataset_to_model_format


router = APIRouter()


class ModelConvertRequest(BaseModel):
    """
    Request body for converting normal dataset into model-required format.

    language:
        Example: Hindi, Bhojpuri, Khortha.

    application_type:
        Example: speech_to_text.

    model_name:
        Example: Wav2Vec2, W2V-BERT, Whisper, NeMo.

    conversion_scope:
        language, script, language_family, or all.
    """

    language: str
    application_type: str = "speech_to_text"
    model_name: str
    conversion_scope: str = "language"


@router.post("/convert-model")
def convert_model_dataset(request: ModelConvertRequest):
    """
    Converts normal dataset into selected model dataset format.

    Example input:
        normal_datasets/hindi/speech_to_text/manifest.csv

    Example output for Wav2Vec2:
        converted_datasets/language_hindi/speech_to_text/wav2vec2/train.csv

    Wav2Vec2 output CSV:
        file_path,text
    """

    return convert_dataset_to_model_format(
        language=request.language,
        application_type=request.application_type,
        model_name=request.model_name,
        conversion_scope=request.conversion_scope
    )