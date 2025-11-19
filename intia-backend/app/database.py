from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator

from app.config import settings

# Créer le moteur SQLAlchemy
# check_same_thread=False est nécessaire pour SQLite avec FastAPI
engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {}
)

# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base pour les modèles déclaratifs
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """
    Dependency FastAPI pour obtenir une session de base de données.

    Utilisation dans les routes :
        @router.get("/items")
        def get_items(db: Session = Depends(get_db)):
            return db.query(Item).all()

    Le pattern Generator avec yield assure que la session
    est toujours fermée après utilisation, même en cas d'erreur.

    Yields:
        Session: Session SQLAlchemy
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """
    Initialise la base de données.
    Crée toutes les tables et insère les données par défaut.
    """
    # Importer tous les modèles ici pour que Base.metadata les connaisse
    from app import models

    # Créer toutes les tables
    Base.metadata.create_all(bind=engine)

    # Insérer les données par défaut
    db = SessionLocal()
    try:
        # Vérifier si les branches existent déjà
        from app.models import Branch
        if db.query(Branch).count() == 0:
            # Créer les 3 branches INTIA
            branches = [
                Branch(name="Direction Générale", code="DG"),
                Branch(name="INTIA-Douala", code="DOUALA"),
                Branch(name="INTIA-Yaoundé", code="YAOUNDE")
            ]
            db.add_all(branches)
            db.commit()

            print("✓ Branches créées avec succès")

        # Créer un utilisateur admin par défaut si aucun utilisateur n'existe
        from app.models import User
        if db.query(User).count() == 0:
            dg_branch = db.query(Branch).filter_by(code="DG").first()
            if dg_branch:
                admin_user = User(
                    username="admin",
                    email="admin@intia.com",
                    branch_id=dg_branch.id,
                    role="admin",
                    is_active=True
                )
                admin_user.set_password("admin123")
                db.add(admin_user)
                db.commit()

                print("✓ Utilisateur admin créé (admin/admin123)")

    finally:
        db.close()
