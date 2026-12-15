from sqlalchemy import Column, String, Float, DateTime, func
from database import Base
import uuid

def nouvelle_reference():
    """Référence lisible type X 346-450-702."""
    return "X " + "-".join(str(uuid.uuid4().int)[:3] for _ in range(3))

class Fiche(Base):
    __tablename__ = "fiches"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    reference = Column(String, unique=True, default=nouvelle_reference)

    # Identité client (tous facultatifs)
    prenom = Column(String, nullable=True)
    nom = Column(String, nullable=True)
    email = Column(String, nullable=True)
    telephone = Column(String, nullable=True)
    adresse = Column(String, nullable=True)
    code_postal = Column(String, nullable=True)

    # Produit
    marque = Column(String, nullable=True)
    modele = Column(String, nullable=True)
    taille = Column(Float, nullable=True)
    score_etat = Column(Float, nullable=True)
    prix_suggere = Column(Float, nullable=True)

    # LE LIEN AVEC L'IMAGE :
    # le chemin GCS est "images/{id}/chaussure.jpg" – déterminé par le serveur,
    # jamais choisi par le client. La fiche est donc propriétaire du chemin.
    image_path = Column(String, nullable=True)   # ex: "abc-123/chaussure.jpg"
    statut_image = Column(String, default="en_attente")  # en_attente | recue

    # Workflow logistique
    statut = Column(String, default="recu")      # recu | evalue | en_vente | rebute

    cree_le = Column(DateTime, server_default=func.now())
    maj_le = Column(DateTime, server_default=func.now(), onupdate=func.now())