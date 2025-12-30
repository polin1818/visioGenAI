from google import genai
from app.config import GEMINI_API_KEY 

# Vérification de la clé
if not GEMINI_API_KEY:
    raise Exception("La clé GEMINI_API_KEY est introuvable. Vérifiez le fichier app/.env")

# On crée un client au lieu de faire genai.configure()
client = genai.Client(api_key=GEMINI_API_KEY)

def generate_image_from_prompt(prompt: str) -> bytes:
    """
    Génère une image depuis un prompt avec le nouveau SDK Google GenAI.
    """
    try:
        # Appel avec le modèle valide
        response = client.models.generate_images(
            model="gemini-2.5-flash",  # <- modèle corrigé
            prompt=prompt,
            config=genai.types.GenerateImagesConfig(
                number_of_images=1,
            )
        )
        
        # Accès aux bytes de l'image (nouvelle syntaxe)
        image_bytes = response.generated_images[0].image.image_bytes
        return image_bytes

    except Exception as e:
        raise Exception(f"Erreur lors de la génération avec Gemini: {str(e)}")
