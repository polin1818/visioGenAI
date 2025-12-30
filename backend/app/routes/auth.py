from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models.user import User, Base
from app.schemas.user_schema import UserCreate, UserLogin, Token
from app.utils.auth_helpers import hash_password, verify_password, create_access_token
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests
from app.config import SECRET_KEY, ALGORITHM

GOOGLE_CLIENT_ID = "13632529148-6fes1gm46gov0v2d8p8q5edhevqj7ia0.apps.googleusercontent.com"

# ----------------------------
# Configuration base de données
# ----------------------------
SQLALCHEMY_DATABASE_URL = "sqlite:///./visioGenAI.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base.metadata.create_all(bind=engine)

# ----------------------------
# Router FastAPI
# ----------------------------
router = APIRouter(prefix="/auth", tags=["Auth"])

# ----------------------------
# Dépendance DB
# ----------------------------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ----------------------------
# Inscription classique
# ----------------------------
@router.post("/register", response_model=Token)
def register(user: UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.email == user.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email déjà utilisé")
    
    hashed_pw = hash_password(user.password)
    new_user = User(email=user.email, hashed_password=hashed_pw)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    access_token = create_access_token(data={"sub": new_user.email})
    return {"access_token": access_token, "token_type": "bearer"}

# ----------------------------
# Connexion classique
# ----------------------------
@router.post("/login", response_model=Token)
def login(user: UserLogin, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.email == user.email).first()
    if not db_user or not verify_password(user.password, db_user.hashed_password):
        raise HTTPException(status_code=401, detail="Email ou mot de passe incorrect")
    
    access_token = create_access_token(data={"sub": db_user.email})
    return {"access_token": access_token, "token_type": "bearer"}

# ----------------------------
# Connexion via Google OAuth
# ----------------------------
@router.post("/google", response_model=Token)
def login_with_google(token: str, db: Session = Depends(get_db)):
    try:
        # Vérifie le token auprès de Google
        idinfo = id_token.verify_oauth2_token(token, google_requests.Request(), GOOGLE_CLIENT_ID)
        email = idinfo['email']
        google_id = idinfo['sub']

        # Vérifie si l'utilisateur existe
        user = db.query(User).filter(User.email == email).first()
        if not user:
            # Crée un nouvel utilisateur Google
            user = User(
                email=email,
                hashed_password=hash_password(google_id),  # mot de passe aléatoire pour OAuth
                google_id=google_id,
                role="free"
            )
            db.add(user)
            db.commit()
            db.refresh(user)

        # Crée le JWT
        access_token = create_access_token(data={"sub": user.email})
        return {"access_token": access_token, "token_type": "bearer"}

    except ValueError:
        raise HTTPException(status_code=400, detail="Token Google invalide")
