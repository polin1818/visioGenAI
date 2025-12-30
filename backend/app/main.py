from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.models.base import Base
from app.database import engine
from app.routes import auth, creations, marketplace
from app.config import MEDIA_DIR

# Création des tables si elles n'existent pas
Base.metadata.create_all(bind=engine)

# Initialisation de FastAPI
app = FastAPI(
    title="VisioGenAI API",
    version="1.0.0",
    description="Plateforme de génération de contenus IA"
)

# Middleware CORS pour tester depuis frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers avec préfixe
app.include_router(auth.router, prefix="/auth", tags=["Auth"])
app.include_router(creations.router, prefix="/creations", tags=["Creations"])
app.include_router(marketplace.router, prefix="/marketplace", tags=["Marketplace"])

# Servir les images générées
MEDIA_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/media", StaticFiles(directory=MEDIA_DIR), name="media")

# Route racine
@app.get("/")
def root():
    return {"message": "🚀 VisioGenAI API fonctionne parfaitement"}
