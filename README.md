# SpeechBuilder AI

### Democratizing Speech Technology for Low-Resource Languages

**Speech Data Collection · Multilingual ASR · Dataset Engineering · Speech AI**

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?logo=javascript&logoColor=black)
![Status](https://img.shields.io/badge/Status-Active_Development-blue)

## Overview

SpeechBuilder AI is a research-oriented platform designed to simplify the development of speech technologies for low-resource and underrepresented languages.

The project aims to bridge the gap between language communities and modern speech AI by automating the process of speech data collection, audio preprocessing, dataset normalization and model-specific dataset preparation.

Its long-term vision is to enable researchers, educators and language communities to develop their own speech recognition and synthesis systems without requiring extensive machine learning engineering expertise.


## Application Interface

The following images are enhanced UI mockups based on
the SpeechBuilder AI prototype.

### 1. Multilingual Speech Dataset Collection

Browser-based speech recording with speaker, emotion,
prosody, speaking rate and voice style annotations.

![Dataset Collection](screenshots/dataset_collection.png)

### 2. Model Selection and Dataset Preparation

Model-specific dataset conversion, cross-lingual dataset
selection and training configuration interface.

![Model Selection](screenshots/model_selection.png)

### 3. Speech Recognition and API Interface

W2V-BERT speech recognition interface demonstrating
the intended inference and API integration workflow.

![Inference and API](screenshots/inference_api.png)


## Motivation

Many languages around the world lack the digital resources and annotated speech datasets required to develop modern speech recognition and synthesis systems.

Developing speech technology for languages such as Magahi and Bhojpuri requires overcoming challenges related to:

- Limited availability of annotated speech data.
- Expensive and time-consuming data collection.
- Inconsistent audio formats and metadata.
- Complex model-specific dataset requirements.
- Limited access to machine learning infrastructure.

SpeechBuilder AI addresses these challenges through a modular, language-independent dataset development workflow.

## System Architecture

```mermaid
flowchart TD
    A[Application Selection] --> B[Language Registration]
    B --> C[Sentence Prompt Management]
    C --> D[Browser-Based Speech Recording]
    D --> E[Master Speech Dataset]
    E --> F[Audio and Text Normalization]
    F --> G[Common Dataset Manifest]
    G --> H[Cross-Lingual Dataset Selection]
    H --> I[Model-Specific Dataset Conversion]
    I -.-> J[Automated Model Training]
    J -.-> K[Evaluation and Inference]
    K -.-> L[API Deployment]
```

Dashed connections represent planned backend functionality.

## Key Features

### 1. Multilingual Data Collection

- Dynamic registration of new languages.
- Language-specific sentence prompts.
- Browser-based microphone recording.
- Audio playback and re-recording.
- Speaker and recording metadata management.

### 2. Rich Speech Annotations

Speech samples can be associated with metadata including:

- Language and script.
- Language family.
- Speaker information.
- Gender tags.
- Prosody and emotion.
- Speaking rate.
- Voice style.

These annotations provide a foundation for multilingual ASR, expressive speech synthesis and speech analysis experiments.

### 3. Automated Audio Preprocessing

- Audio conversion using FFmpeg.
- Mono-channel WAV generation.
- 16 kHz audio preparation for ASR.
- 24 kHz audio preparation for TTS-oriented workflows.
- Transcript normalization.
- Invalid sample filtering.
- Automated dataset manifests and processing summaries.

### 4. Cross-Lingual Dataset Engineering

Datasets can be selected and combined according to:

| Scope | Description |
|---|---|
| Language | Individual language datasets |
| Script | Languages sharing a writing system |
| Language family | Linguistically related languages |
| All | Available normalized datasets |

This functionality is intended to facilitate experiments in multilingual learning, cross-lingual transfer and low-resource speech recognition.

### 5. Model-Specific Dataset Conversion

| Model | Dataset export |
|---|---|
| Whisper | Implemented |
| Wav2Vec2 | Implemented |
| Wav2Vec-BERT | Implemented |
| NVIDIA NeMo | Implemented |
| VITS | TTS-oriented export |
| XTTS | TTS-oriented export |
| Piper | TTS-oriented export |
| SeamlessM4T | Planned dedicated integration |

Dataset conversion includes automatic train, validation and test partitioning. The current split is sample-based; speaker-disjoint partitioning is a future improvement.

Dataset export support does not imply that model training has been implemented or that every exported format has been validated against its corresponding training framework.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| Frontend | HTML, CSS, JavaScript |
| Audio recording | Browser MediaRecorder API |
| Audio processing | FFmpeg |
| Data validation | Pydantic |
| Dataset representation | CSV, JSON, JSONL |
| API documentation | OpenAPI, Swagger UI |

## Repository Structure

```text
SpeechBuilder-AI/
├── backend/
│   ├── main.py
│   ├── requirements.txt
│   ├── database/
│   ├── routes/
│   │   ├── audio_routes.py
│   │   ├── dataset_routes.py
│   │   ├── language_routes.py
│   │   ├── model_dataset_routes.py
│   │   ├── model_routes.py
│   │   ├── project_routes.py
│   │   ├── sample_routes.py
│   │   └── sentence_routes.py
│   └── services/
│       ├── audio_processor.py
│       ├── dataset_converter.py
│       └── model_dataset_converter.py
├── frontend/
│   └── index.html
├── language_texts/
├── workers/
├── master_datasets/
├── trained_models/
├── generated_apis/
├── .gitignore
└── README.md
```

Runtime datasets, private recordings and trained model weights are excluded from version control.

## Getting Started

### Prerequisites

- Python 3.10 or later (recommended)
- FFmpeg available on the system PATH
- A modern web browser with microphone access

### Backend Setup

From the repository root:

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```

The backend will be available at:

```text
http://127.0.0.1:8000
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

### Frontend Setup

Open a second terminal from the repository root:

```bash
cd frontend
python -m http.server 5500
```

Open the following URL in your browser:

```text
http://localhost:5500
```

### Example Workflow

1. Select Speech-to-Text as the application.
2. Select or register a language.
3. Create a dataset project.
4. Record the displayed sentences.
5. Review and save the recordings.
6. Normalize the collected dataset.
7. Select a target model and conversion scope.
8. Export the model-specific dataset.

## API Reference

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /languages/ | Retrieve languages |
| POST | /languages/add | Register a language |
| POST | /projects/create | Create a dataset project |
| GET | /sentences/next/{language} | Retrieve a sentence prompt |
| POST | /samples/save | Save speech samples |
| POST | /audio/save | Save and process audio |
| GET | /datasets/ffmpeg-check | Check FFmpeg availability |
| POST | /datasets/normalize | Normalize speech datasets |
| POST | /datasets/convert-model | Export model-specific datasets |

## Research Applications

SpeechBuilder AI is intended to support research in:

- Low-resource automatic speech recognition.
- Multilingual speech processing.
- Cross-lingual transfer learning.
- Language documentation and preservation.
- Expressive speech synthesis.
- Mother-tongue educational AI.
- Community-driven speech dataset development.

## Development Roadmap

- [x] Language registration and project management
- [x] Browser-based speech recording
- [x] Speech metadata management
- [x] Audio preprocessing and normalization
- [x] Model-specific dataset conversion
- [x] Cross-lingual dataset grouping
- [ ] Automated Whisper fine-tuning
- [ ] Wav2Vec2 and Wav2Vec-BERT training workers
- [ ] Speaker-disjoint dataset partitioning
- [ ] WER and CER evaluation
- [ ] Training job management
- [ ] Model inference services
- [ ] Automated API deployment
- [ ] Containerized deployment
- [ ] Authentication and contributor consent management

## Current Status

SpeechBuilder AI is an independent research and engineering project under active development.

The current implementation focuses on speech data collection and dataset engineering. Training progress, inference and API generation are currently frontend demonstrations rather than functional model execution.

The application is intended for local development and experimentation, not public production deployment.

## Responsible Speech AI

Speech recordings should be collected with informed consent. Contributors should understand how their recordings will be stored, processed and used for model development.

Private recordings, personal speaker information and restricted datasets should not be published without appropriate authorization.

## Author

**Vidya Sagar**

MSc Speech Technology — University of Groningen, Netherlands

Background in Statistics, NLP, speech engineering and low-resource speech recognition research.

Research interests: multilingual ASR and TTS, low-resource speech technology, language preservation and inclusive educational AI.

[LinkedIn](https://www.linkedin.com/in/vidya-sagar94) | [Portfolio](https://sagar94.pythonanywhere.com)

---

*Making speech technology accessible to every language community.*