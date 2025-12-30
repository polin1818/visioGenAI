# app/utils/helpers.py

from passlib.context import CryptContext
from datetime import datetime, timedelta, date
from jose import jwt
from fastapi import HTTPException
from app.config import SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES
from app.models.user import User

# ----------------------------
# Hachage des mots de passe
# ----------------------------
pwd_context = CryptContext(schemes=["sha256_crypt"], deprecated="auto")

def hash_password(password: str) -> str:
    """
    Hache un mot de passe en utilisant sha256_crypt
    """
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Vérifie si un mot de passe correspond au hash
    """
    return pwd_context.verify(plain_password, hashed_password)

# ----------------------------
# JWT
# ----------------------------
def create_access_token(data: dict, expires_minutes: int = ACCESS_TOKEN_EXPIRE_MINUTES) -> str:
    """
    Crée un token JWT avec un temps d'expiration
    """
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=expires_minutes)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

# ----------------------------
# Gestion des quotas
# ----------------------------
def reset_daily_quota_if_needed(user: User):
    """
    Réinitialise le quota journalier si l'utilisateur n'a pas encore généré aujourd'hui
    """
    if user.last_usage_reset.date() != date.today():
        user.daily_usage = 0
        user.last_usage_reset = datetime.utcnow()

def can_generate(user: User) -> bool:
    """
    Vérifie si l'utilisateur peut générer une nouvelle création
    """
    reset_daily_quota_if_needed(user)

    # Admin = illimité
    if user.role == "admin":
        return True

    # Premium = illimité
    if user.role == "premium":
        return True

    # Free = 5 requêtes/jour
    if user.role == "free":
        return user.daily_usage < 5

    # Visiteur = 5 requêtes par défaut
    if user.role == "visitor":
        return user.daily_usage < 5

    return False

def consume_generation(user: User, credits_needed: int = 1):
    """
    Consomme le quota ou les crédits de l'utilisateur lors d'une génération
    """
    # Admin et premium = pas de limite
    if user.role in ["admin", "premium"]:
        return

    # Free ou visitor = incrémente daily_usage
    if user.role in ["free", "visitor"]:
        user.daily_usage += 1

    # Si utilisateur payant avec crédits
    if user.credits >= credits_needed:
        user.credits -= credits_needed
    elif user.role not in ["free", "visitor"]:
        raise HTTPException(status_code=403, detail="Crédits insuffisants")

# ----------------------------
# Autres helpers
# ----------------------------
def get_remaining_quota(user: User) -> int:
    """
    Retourne le quota restant de l'utilisateur
    """
    if user.role in ["admin", "premium"]:
        return float("inf")  # Illimité
    return max(0, 5 - user.daily_usage)
