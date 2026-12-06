from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routes.model_dataset_routes import router as model_dataset_router
from routes.language_routes import router as language_router
from routes.project_routes import router as project_router
from routes.sample_routes import router as sample_router
from routes.sentence_routes import router as sentence_router
from routes.dataset_routes import router as dataset_router
from routes.audio_routes import router as audio_router
app = FastAPI(title="AI Voice Dataset Builder")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(language_router, prefix="/languages", tags=["Languages"])
app.include_router(project_router, prefix="/projects", tags=["Projects"])
app.include_router(sample_router, prefix="/samples", tags=["Samples"])
app.include_router(sentence_router, prefix="/sentences", tags=["Sentences"])
app.include_router(dataset_router, prefix="/datasets", tags=["Datasets"])
app.include_router(audio_router, prefix="/audio", tags=["Audio"])
app.include_router(model_dataset_router, prefix="/datasets", tags=["Model Dataset Conversion"])
@app.get("/")
def home():
    return {"message": "Backend running"}