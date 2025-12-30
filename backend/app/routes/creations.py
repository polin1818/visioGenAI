from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List, Dict
from uuid import uuid4
import base64
from pathlib import Path
import traceback

from app.database import get_db
from app.models.creation import Creation
from app.models.user import User
from app.services.quota_service import can_generate, consume_generation
from app.services.gemini_service import generate_image_from_prompt
from .auth_dependencies import get_current_user
from app.config import MEDIA_DIR

# S'assurer que le dossier média existe
MEDIA_DIR.mkdir(parents=True, exist_ok=True)

router = APIRouter(prefix="/creations", tags=["Creations"])

class PromptSchema(BaseModel):
    prompt: str

# ---------------------------
# GET: Récupérer les créations
# ---------------------------
@router.get("/", response_model=List[Dict])
def get_creations(
    current_user: Optional[User] = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Si utilisateur connecté → retourne toutes ses créations
    Si visiteur → retourne 5 créations publiques
    """
    print(f"[LOG] get_creations appelé par: {current_user.email if current_user else 'visiteur'}")
    if not current_user:
        creations = db.query(Creation).filter(Creation.user_id == None).limit(5).all()
    else:
        creations = db.query(Creation).filter(Creation.user_id == current_user.id).all()

    print(f"[LOG] Nombre de créations récupérées: {len(creations)}")
    return [
        {
            "id": c.id,
            "type": c.type,
            "prompt": c.prompt,
            "url": c.url,
            "extra_data": c.extra_data,
            "created_at": c.created_at
        }
        for c in creations
    ]

# ---------------------------
# POST: Générer une création
# ---------------------------
@router.post("/generate")
def generate_creation(
    data: PromptSchema,
    current_user: Optional[User] = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Génère une image depuis un prompt.
    Si utilisateur non connecté → user.id = 0 (visiteur)
    """
    user = current_user
    if not user:
        from app.models.user import User as UserModel
        user = UserModel(id=0, email="visitor", role="visitor", daily_usage=0, credits=0)

    print(f"[LOG] generate_creation appelé par: {user.email}, rôle: {user.role}")
    print(f"[LOG] Prompt reçu: {data.prompt}")
    print(f"[LOG] Quota avant génération: daily_usage={user.daily_usage}, credits={user.credits}")

    # Vérifie quota / crédits
    if not can_generate(user):
        raise HTTPException(status_code=403, detail="Quota ou crédits épuisés")

    try:
        # Génération image via service Gemini
        image_bytes = generate_image_from_prompt(data.prompt)
        print(f"[LOG] Type de retour generate_image_from_prompt: {type(image_bytes)}")
        if isinstance(image_bytes, str):
            image_bytes = base64.b64decode(image_bytes)

        image_name = f"{uuid4().hex}.png"
        image_path = MEDIA_DIR / image_name
        with open(image_path, "wb") as f:
            f.write(image_bytes)
        image_url = f"/media/{image_name}"
        print(f"[LOG] Image générée et sauvegardée: {image_path}")

    except Exception as e:
        print("[ERROR] Erreur lors de la génération de l'image:", traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Erreur génération image: {str(e)}")

    # Sauvegarde en base si utilisateur authentifié
    creation_id = None
    if user.id != 0:
        try:
            print(f"[LOG] Consommation du quota pour {user.email}")
            consume_generation(user)
            print(f"[LOG] Quota après consommation: daily_usage={user.daily_usage}, credits={user.credits}")

            new_creation = Creation(
                user_id=user.id,
                type="image",
                prompt=data.prompt,
                url=image_url,
                extra_data={"source": "Gemini"}
            )
            db.add(new_creation)
            db.commit()
            db.refresh(new_creation)
            creation_id = new_creation.id
            print(f"[LOG] Création enregistrée en base, ID: {creation_id}")

        except Exception as e:
            db.rollback()
            if image_path.exists():
                image_path.unlink()
            print("[ERROR] Erreur base de données lors de la création:", traceback.format_exc())
            raise HTTPException(status_code=500, detail=f"Erreur base de données: {str(e)}")

    return {
        "status": "success",
        "creation_id": creation_id,
        "image_url": image_url,
        "remaining_quota": (
            "illimité" if user.role in ["premium", "admin"] else max(0, 5 - user.daily_usage)
        )
    }
