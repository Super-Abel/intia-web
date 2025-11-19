from app.repositories.client_repository import ClientRepository
from app.services.audit_service import AuditService
from sqlalchemy.exc import IntegrityError


class ClientService:
    """
    Service de gestion des clients.
    Implémente la logique métier et orchestre les opérations sur les clients.

    Ce service utilise le pattern Service Layer pour :
    - Centraliser la logique métier
    - Coordonner les repositories
    - Gérer les transactions
    - Assurer la traçabilité via AuditService
    """

    def __init__(self):
        """Initialise le service avec le repository client."""
        self.client_repo = ClientRepository()

    def get_all_clients(self, page=1, per_page=20, branch_id=None):
        """
        Récupère tous les clients avec pagination optionnelle.

        Args:
            page (int): Numéro de page
            per_page (int): Éléments par page
            branch_id (int, optional): Filtrer par branche

        Returns:
            Pagination: Résultats paginés
        """
        if branch_id:
            return self.client_repo.get_by_branch(branch_id, page, per_page)

        return self.client_repo.paginate(page=page, per_page=per_page, order_by=['last_name', 'first_name'])

    def get_client_by_id(self, client_id):
        """
        Récupère un client par son ID.

        Args:
            client_id (int): ID du client

        Returns:
            Client: Instance du client ou None

        Raises:
            ValueError: Si le client n'existe pas
        """
        client = self.client_repo.get_by_id(client_id)

        if not client:
            raise ValueError(f"Client with ID {client_id} not found")

        return client

    def search_clients(self, query_string, page=1, per_page=20):
        """
        Recherche des clients par nom, email ou téléphone.

        Args:
            query_string (str): Chaîne de recherche
            page (int): Numéro de page
            per_page (int): Éléments par page

        Returns:
            Pagination: Résultats paginés
        """
        return self.client_repo.search(query_string, page, per_page)

    def create_client(self, client_data, user_id=None):
        """
        Crée un nouveau client.

        Args:
            client_data (dict): Données du client {
                'first_name': str,
                'last_name': str,
                'email': str,
                'phone': str (optional),
                'address': str (optional),
                'branch_id': int
            }
            user_id (int, optional): ID de l'utilisateur créant le client (pour audit)

        Returns:
            Client: Instance du client créé

        Raises:
            ValueError: Si validation échoue
            IntegrityError: Si email déjà existant
        """
        # Validation métier : vérifier l'unicité de l'email
        if self.client_repo.email_exists(client_data.get('email')):
            raise ValueError(f"Email {client_data.get('email')} already exists")

        try:
            # Créer le client via le repository
            client = self.client_repo.create(**client_data)

            # Audit : enregistrer la création
            if user_id:
                AuditService.log_create(
                    user_id=user_id,
                    entity_type='Client',
                    entity_id=client.id,
                    entity_data={
                        'first_name': client.first_name,
                        'last_name': client.last_name,
                        'email': client.email
                    }
                )

            return client

        except IntegrityError as e:
            raise ValueError(f"Database integrity error: {str(e)}")

    def update_client(self, client_id, client_data, user_id=None):
        """
        Met à jour un client existant.

        Args:
            client_id (int): ID du client à mettre à jour
            client_data (dict): Nouvelles données du client
            user_id (int, optional): ID de l'utilisateur (pour audit)

        Returns:
            Client: Instance du client mis à jour

        Raises:
            ValueError: Si client introuvable ou validation échoue
            IntegrityError: Si email déjà utilisé par un autre client
        """
        # Récupérer le client
        client = self.get_client_by_id(client_id)

        # Sauvegarder l'état avant modification (pour audit)
        old_data = client.to_dict() if user_id else None

        # Validation : vérifier l'unicité de l'email si modifié
        if 'email' in client_data:
            if self.client_repo.email_exists(client_data['email'], exclude_id=client_id):
                raise ValueError(f"Email {client_data['email']} already exists")

        try:
            # Mettre à jour via le repository
            updated_client = self.client_repo.update(client, **client_data)

            # Audit : enregistrer la modification
            if user_id:
                AuditService.log_update(
                    user_id=user_id,
                    entity_type='Client',
                    entity_id=client_id,
                    old_data=old_data,
                    new_data=updated_client.to_dict()
                )

            return updated_client

        except IntegrityError as e:
            raise ValueError(f"Database integrity error: {str(e)}")

    def delete_client(self, client_id, user_id=None):
        """
        Supprime un client.

        Args:
            client_id (int): ID du client à supprimer
            user_id (int, optional): ID de l'utilisateur (pour audit)

        Returns:
            bool: True si succès

        Raises:
            ValueError: Si client introuvable
            IntegrityError: Si le client a des assurances liées (contrainte FK)
        """
        # Récupérer le client
        client = self.get_client_by_id(client_id)

        # Sauvegarder les données avant suppression (pour audit)
        client_data = client.to_dict() if user_id else None

        # Vérification métier : un client avec des assurances ne peut pas être supprimé
        # Cette vérification est optionnelle car la contrainte FK empêchera déjà la suppression
        if client.insurances.count() > 0:
            raise ValueError(
                f"Cannot delete client {client_id}: {client.insurances.count()} insurance(s) linked. "
                "Please delete or reassign insurances first."
            )

        try:
            # Supprimer via le repository
            self.client_repo.delete(client)

            # Audit : enregistrer la suppression
            if user_id:
                AuditService.log_delete(
                    user_id=user_id,
                    entity_type='Client',
                    entity_id=client_id,
                    entity_data=client_data
                )

            return True

        except IntegrityError as e:
            raise ValueError(f"Cannot delete client: {str(e)}")

    def get_client_with_insurances(self, client_id):
        """
        Récupère un client avec toutes ses assurances.

        Args:
            client_id (int): ID du client

        Returns:
            dict: {
                'client': Client,
                'insurances': list of Insurance
            }
        """
        client = self.get_client_by_id(client_id)

        return {
            'client': client,
            'insurances': client.insurances.all()
        }

    def count_clients(self, branch_id=None):
        """
        Compte le nombre total de clients.

        Args:
            branch_id (int, optional): Filtrer par branche

        Returns:
            int: Nombre de clients
        """
        if branch_id:
            return self.client_repo.count_by_branch(branch_id)

        return self.client_repo.count()

    def get_recent_clients(self, limit=10):
        """
        Récupère les clients créés récemment.

        Args:
            limit (int): Nombre de clients

        Returns:
            list: Liste des clients récents
        """
        return self.client_repo.get_recent_clients(limit)
