"""API Pieds Nickelés – point d'entrée.
Étape 1 : structure et connexion. Les routes (étape 3) seront
ajoutées dans routers/fiches.py et routers/images.py.
"""
from fastapi import FastAPI
from database import Base, engine

# Crée les tables au démarrage (remplacé par Alembic plus tard)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="API Pieds Nickelés",
    description="Fiches de retour client + photos, pour le tri logistique.",
    version="0.1.0",
)

@app.get("/", tags=["health"])
def health():
    """Health check pour Cloud Run – seule route autorisée à la racine."""
    return {"status": "ok"}