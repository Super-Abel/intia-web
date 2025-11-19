from app.models import db
from sqlalchemy.exc import IntegrityError, SQLAlchemyError


class BaseRepository:
    """
    Repository de base fournissant les opérations CRUD communes.
    Utilise le pattern Repository pour abstraire l'accès aux données.

    Le pattern Repository offre plusieurs avantages :
    - Centralise la logique d'accès aux données
    - Facilite les tests (mockage facile)
    - Permet de changer facilement d'ORM ou de base de données
    - Respecte le principe de responsabilité unique (SRP)
    """

    def __init__(self, model):
        """
        Initialise le repository avec un modèle SQLAlchemy.

        Args:
            model: Classe du modèle SQLAlchemy
        """
        self.model = model

    def get_all(self, filters=None, order_by=None, limit=None, offset=None):
        """
        Récupère tous les enregistrements avec filtres et pagination optionnels.

        Args:
            filters (dict): Dictionnaire de filtres {champ: valeur}
            order_by: Champ ou liste de champs pour le tri
            limit (int): Nombre maximum de résultats
            offset (int): Nombre de résultats à ignorer

        Returns:
            list: Liste d'objets du modèle
        """
        query = self.model.query

        # Appliquer les filtres
        if filters:
            for key, value in filters.items():
                if hasattr(self.model, key):
                    query = query.filter(getattr(self.model, key) == value)

        # Appliquer le tri
        if order_by:
            if isinstance(order_by, list):
                for field in order_by:
                    if hasattr(self.model, field):
                        query = query.order_by(getattr(self.model, field))
            else:
                if hasattr(self.model, order_by):
                    query = query.order_by(getattr(self.model, order_by))

        # Appliquer la pagination
        if offset:
            query = query.offset(offset)
        if limit:
            query = query.limit(limit)

        return query.all()

    def get_by_id(self, id):
        """
        Récupère un enregistrement par son ID.

        Args:
            id (int): ID de l'enregistrement

        Returns:
            Object: Instance du modèle ou None si non trouvé
        """
        return self.model.query.get(id)

    def get_by(self, **kwargs):
        """
        Récupère le premier enregistrement correspondant aux critères.

        Args:
            **kwargs: Critères de recherche (field=value)

        Returns:
            Object: Instance du modèle ou None si non trouvé

        Exemple:
            user = user_repo.get_by(email='user@example.com')
        """
        return self.model.query.filter_by(**kwargs).first()

    def filter_by(self, **kwargs):
        """
        Récupère tous les enregistrements correspondant aux critères.

        Args:
            **kwargs: Critères de recherche (field=value)

        Returns:
            list: Liste d'instances du modèle

        Exemple:
            clients = client_repo.filter_by(branch_id=1)
        """
        return self.model.query.filter_by(**kwargs).all()

    def paginate(self, page=1, per_page=20, filters=None, order_by=None):
        """
        Récupère une page de résultats avec métadonnées de pagination.

        Args:
            page (int): Numéro de page (commence à 1)
            per_page (int): Nombre d'éléments par page
            filters (dict): Filtres à appliquer
            order_by: Champ(s) de tri

        Returns:
            Pagination: Objet de pagination Flask-SQLAlchemy avec items et métadonnées
        """
        query = self.model.query

        # Appliquer les filtres
        if filters:
            for key, value in filters.items():
                if hasattr(self.model, key):
                    query = query.filter(getattr(self.model, key) == value)

        # Appliquer le tri
        if order_by:
            if isinstance(order_by, list):
                for field in order_by:
                    if hasattr(self.model, field):
                        query = query.order_by(getattr(self.model, field))
            else:
                if hasattr(self.model, order_by):
                    query = query.order_by(getattr(self.model, order_by))

        # Pagination avec Flask-SQLAlchemy
        return query.paginate(page=page, per_page=per_page, error_out=False)

    def create(self, **kwargs):
        """
        Crée un nouvel enregistrement.

        Args:
            **kwargs: Attributs de l'objet à créer

        Returns:
            Object: Instance créée ou None en cas d'erreur

        Raises:
            IntegrityError: Si violation de contrainte d'unicité ou de clé étrangère
            SQLAlchemyError: Autres erreurs de base de données
        """
        try:
            instance = self.model(**kwargs)
            db.session.add(instance)
            db.session.commit()
            return instance
        except IntegrityError as e:
            db.session.rollback()
            raise e
        except SQLAlchemyError as e:
            db.session.rollback()
            raise e

    def update(self, instance, **kwargs):
        """
        Met à jour un enregistrement existant.

        Args:
            instance: Instance du modèle à mettre à jour
            **kwargs: Attributs à mettre à jour

        Returns:
            Object: Instance mise à jour ou None en cas d'erreur

        Raises:
            IntegrityError: Si violation de contrainte
            SQLAlchemyError: Autres erreurs de base de données
        """
        try:
            for key, value in kwargs.items():
                if hasattr(instance, key):
                    setattr(instance, key, value)

            db.session.commit()
            return instance
        except IntegrityError as e:
            db.session.rollback()
            raise e
        except SQLAlchemyError as e:
            db.session.rollback()
            raise e

    def delete(self, instance):
        """
        Supprime un enregistrement.

        Args:
            instance: Instance du modèle à supprimer

        Returns:
            bool: True si succès, False en cas d'erreur

        Raises:
            IntegrityError: Si violation de contrainte (ex: FK)
            SQLAlchemyError: Autres erreurs de base de données
        """
        try:
            db.session.delete(instance)
            db.session.commit()
            return True
        except IntegrityError as e:
            db.session.rollback()
            raise e
        except SQLAlchemyError as e:
            db.session.rollback()
            raise e

    def count(self, filters=None):
        """
        Compte le nombre d'enregistrements correspondant aux filtres.

        Args:
            filters (dict): Filtres à appliquer

        Returns:
            int: Nombre d'enregistrements
        """
        query = self.model.query

        if filters:
            for key, value in filters.items():
                if hasattr(self.model, key):
                    query = query.filter(getattr(self.model, key) == value)

        return query.count()

    def exists(self, **kwargs):
        """
        Vérifie si un enregistrement existe.

        Args:
            **kwargs: Critères de recherche

        Returns:
            bool: True si existe, False sinon

        Exemple:
            exists = client_repo.exists(email='test@example.com')
        """
        return self.model.query.filter_by(**kwargs).first() is not None
