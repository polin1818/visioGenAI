# app/routes/marketplace.py
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import Optional

from app.models.user import User
from app.models.creation import Creation
from app.database import get_db
from app.dependencies import get_current_user
from app.services.quota_service import can_generate, consume_generation, reset_daily_quota_if_needed

router = APIRouter(prefix="/marketplace", tags=["Marketplace"])

# ----------------------------
# Lister toutes les créations publiques
# ----------------------------
@router.get("/")
def list_public_creations(db: Session = Depends(get_db), user: Optional[User] = Depends(get_current_user)):
    creations = db.query(Creation).filter(Creation.is_public == True).all()
    return [
        {
            "id": c.id,
            "type": c.type,
            "prompt": c.prompt,
            "url": c.url,
            "owner_id": c.user_id,
            "created_at": c.created_at,
            "extra_data": c.extra_data,
        }
        for c in creations
    ]

# ----------------------------
# Détails d’une création
# ----------------------------
@router.get("/{creation_id}")
def get_creation(creation_id: int, db: Session = Depends(get_db)):
    creation = db.query(Creation).filter(Creation.id == creation_id).first()
    if not creation:
        raise HTTPException(status_code=404, detail="Création non trouvée")
    return creation

# ----------------------------
# Publier une création
# ----------------------------
@router.post("/publish")
def publish_creation(
    creation_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    if user.role not in ["free", "premium", "admin"]:
        raise HTTPException(status_code=403, detail="Accès refusé")

    creation = db.query(Creation).filter(Creation.id == creation_id, Creation.user_id == user.id).first()
    if not creation:
        raise HTTPException(status_code=404, detail="Création non trouvée")

    creation.is_public = True
    db.commit()
    db.refresh(creation)
    return {"message": "Création publiée avec succès", "creation": creation}

# ----------------------------
# Modifier une création publiée
# ----------------------------
@router.patch("/{creation_id}")
def modify_creation(
    creation_id: int,
    prompt: Optional[str] = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    creation = db.query(Creation).filter(Creation.id == creation_id).first()
    if not creation:
        raise HTTPException(status_code=404, detail="Création non trouvée")
    if user.id != creation.user_id and user.role != "admin":
        raise HTTPException(status_code=403, detail="Vous ne pouvez pas modifier cette création")

    if prompt:
        creation.prompt = prompt
    db.commit()
    db.refresh(creation)
    return {"message": "Création modifiée", "creation": creation}

# ----------------------------
# Supprimer une création
# ----------------------------
@router.delete("/{creation_id}")
def delete_creation(
    creation_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    creation = db.query(Creation).filter(Creation.id == creation_id).first()
    if not creation:
        raise HTTPException(status_code=404, detail="Création non trouvée")
    if user.id != creation.user_id and user.role != "admin":
        raise HTTPException(status_code=403, detail="Vous ne pouvez pas supprimer cette création")

    db.delete(creation)
    db.commit()
    return {"message": "Création supprimée avec succès"}

# ----------------------------
# Acheter une création premium
# ----------------------------
@router.post("/buy/{creation_id}")
def buy_creation(
    creation_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    creation = db.query(Creation).filter(Creation.id == creation_id, Creation.is_public == True).first()
    if not creation:
        raise HTTPException(status_code=404, detail="Création non trouvée ou non publique")

    # Exemple: chaque création premium coûte 5 crédits
    cost = 5
    if user.credits < cost and user.role != "premium":
        raise HTTPException(status_code=403, detail="Crédits insuffisants pour acheter cette création")

    if user.role != "premium":
        user.credits -= cost
        db.commit()

    return {"message": f"Création achetée avec succès, {cost} crédits dépensés"}

# ----------------------------
# Voir solde de crédits
# ----------------------------
@router.get("/credits/")
def get_credits(user: User = Depends(get_current_user)):
    return {"email": user.email, "role": user.role, "credits": user.credits}

# ----------------------------
# Acheter des crédits
# ----------------------------
@router.post("/credits/buy")
def buy_credits(amount: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if amount <= 0:
        raise HTTPException(status_code=400, detail="Montant invalide")
    user.credits += amount
    db.commit()
    return {"message": f"{amount} crédits ajoutés à votre compte", "credits": user.credits}
