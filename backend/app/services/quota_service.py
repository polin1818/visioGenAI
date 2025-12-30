from datetime import datetime, date
from fastapi import HTTPException
from app.models.user import User

# -----------------------------
# Réinitialisation du quota journalier
# -----------------------------
def reset_daily_quota_if_needed(user: User):
    """
    Réinitialise le quota journalier si la date de last_usage_reset est différente d'aujourd'hui
    ou si last_usage_reset est None.
    """
    if user.last_usage_reset is None or user.last_usage_reset.date() != date.today():
        user.daily_usage = 0
        user.last_usage_reset = datetime.utcnow()

# -----------------------------
# Vérifier si l'utilisateur peut générer une création
# -----------------------------
def can_generate(user: User):
    reset_daily_quota_if_needed(user)

    # Admin = illimité
    if user.role == "admin":
        return True

    # Premium = illimité ou selon crédits si implémenté
    if user.role == "premium":
        return True

    # Free user = max 5 créations/jour + crédits si disponibles
    if user.role == "free":
        if user.daily_usage < 5:
            return True
        elif user.credits > 0:
            return True
        else:
            return False

    # Visiteur non connecté = max 5 créations
    if user.role == "visitor":
        if user.daily_usage < 5:
            return True
        else:
            return False

    return False

# -----------------------------
# Consommer le quota ou les crédits
# -----------------------------
def consume_generation(user: User):
    if user.role in ["free", "visitor"]:
        if user.daily_usage < 5:
            user.daily_usage += 1
        elif user.credits > 0:
            user.credits -= 1
        else:
            raise HTTPException(status_code=403, detail="Quota ou crédits épuisés")
    elif user.role in ["premium", "admin"]:
        # Premium/Admin = illimité
        pass
