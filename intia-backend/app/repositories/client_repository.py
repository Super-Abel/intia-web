from app.models import Client
from app.repositories.base_repository import BaseRepository
from sqlalchemy import or_


class ClientRepository(BaseRepository):
    """
    Repository spécialisé pour les clients.
    Hérite de BaseRepository et ajoute des méthodes spécifiques au domaine Client.
    """

    def __init__(self):
        """Initialise le repository avec le modèle Client."""
        super().__init__(Client)

    def search(self, query_string, page=1, per_page=20):
        """
        Recherche des clients par nom, email ou téléphone.
        Utilise une recherche insensible à la casse avec LIKE.

        Args:
            query_string (str): Chaîne de recherche
            page (int): Numéro de page
            per_page (int): Éléments par page

        Returns:
            Pagination: Résultats paginés

        Exemple:
            results = client_repo.search('john', page=1, per_page=20)
        """
        search_pattern = f'%{query_string}%'

        # Recherche sur plusieurs champs avec OR
        query = Client.query.filter(
            or_(
                Client.first_name.ilike(search_pattern),
                Client.last_name.ilike(search_pattern),
                Client.email.ilike(search_pattern),
                Client.phone.ilike(search_pattern)
            )
        )

        return query.paginate(page=page, per_page=per_page, error_out=False)

    def get_by_email(self, email):
        """
        Récupère un client par son email (unique).

        Args:
            email (str): Email du client

        Returns:
            Client: Instance du client ou None
        """
        return self.get_by(email=email)

    def get_by_branch(self, branch_id, page=1, per_page=20):
        """
        Récupère tous les clients d'une branche spécifique.

        Args:
            branch_id (int): ID de la branche
            page (int): Numéro de page
            per_page (int): Éléments par page

        Returns:
            Pagination: Résultats paginés
        """
        return self.paginate(
            page=page,
            per_page=per_page,
            filters={'branch_id': branch_id},
            order_by=['last_name', 'first_name']
        )

    def get_clients_with_insurances(self, page=1, per_page=20):
        """
        Récupère les clients avec leurs assurances (eager loading).
        Utilise joinedload pour éviter le problème N+1 queries.

        Args:
            page (int): Numéro de page
            per_page (int): Éléments par page

        Returns:
            Pagination: Résultats paginés avec assurances préchargées
        """
        from sqlalchemy.orm import joinedload

        query = Client.query.options(joinedload(Client.insurances))
        return query.paginate(page=page, per_page=per_page, error_out=False)

    def email_exists(self, email, exclude_id=None):
        """
        Vérifie si un email existe déjà (pour validation d'unicité).

        Args:
            email (str): Email à vérifier
            exclude_id (int): ID à exclure de la vérification (pour update)

        Returns:
            bool: True si l'email existe, False sinon

        Exemple:
            # Pour vérification lors de la création
            exists = client_repo.email_exists('test@example.com')

            # Pour vérification lors de la mise à jour (exclure le client courant)
            exists = client_repo.email_exists('test@example.com', exclude_id=5)
        """
        query = Client.query.filter_by(email=email)

        if exclude_id:
            query = query.filter(Client.id != exclude_id)

        return query.first() is not None

    def count_by_branch(self, branch_id):
        """
        Compte le nombre de clients dans une branche.

        Args:
            branch_id (int): ID de la branche

        Returns:
            int: Nombre de clients
        """
        return self.count(filters={'branch_id': branch_id})

    def get_recent_clients(self, limit=10):
        """
        Récupère les clients créés récemment.

        Args:
            limit (int): Nombre de clients à récupérer

        Returns:
            list: Liste des clients récents
        """
        return Client.query.order_by(Client.created_at.desc()).limit(limit).all()
