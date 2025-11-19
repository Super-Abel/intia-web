import os
from dotenv import load_dotenv

# Charger le fichier .env si présent
load_dotenv(".env")

class Config:
    """Configuration générale pour Flask."""
    
    # Application
    APP_NAME = os.getenv("APP_NAME", "INTIA Assurance API")
    APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
    DEBUG = os.getenv("DEBUG", "True") == "True"
    
    # Base de données
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./intia.db")
    
    # Sécurité JWT
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "jwt-secret-key-change-in-production")
    ALGORITHM = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 60))
    REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", 30))
    
    # CORS
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:4200").split(",")
    
    # Pagination
    DEFAULT_PAGE_SIZE = int(os.getenv("DEFAULT_PAGE_SIZE", 20))
    MAX_PAGE_SIZE = int(os.getenv("MAX_PAGE_SIZE", 100))
    
    # Logs
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    
    # Serveur
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", 5000))


class ProductionConfig(Config):
    """Configuration spécifique pour la production."""
    DEBUG = False
    LOG_LEVEL = os.getenv("LOG_LEVEL", "WARNING")


# Fonction utilitaire pour récupérer la configuration selon l'environnement
def get_config():
    env = os.getenv("ENVIRONMENT", "development").lower()
    if env == "production":
        return ProductionConfig()
    return Config()


# Instance globale
config = get_config()
