from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.products import router as products_router
from app.api.recommendations import router as recommendations_router
from app.api.search import router as search_router
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(title="Stylemate API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

app.include_router(products_router)
app.include_router(search_router)
app.include_router(recommendations_router)


@app.get("/")
def home():
    return {"message": "Welcome to Stylemate!"}


@app.get("/health")
def health():
    return {"status": "healthy"}