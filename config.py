"""Charge la configuration. En local : .env ; en prod (Cloud Run) :
variables d'environnement. Un seul endroit à maintenir."""
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Base de données
    db_url: str                       # postgresql://user:pass@host:5432/piedsnickeles
    # Bucket images
    gcs_bucket_images: str = "pn-images"
    # Vérification des tokens Google Sign-In
    google_client_id: str
    # URLs signées : durée de validité en minutes
    signed_url_expiry: int = 15

    class Config:
        env_file = ".env"

settings = Settings()