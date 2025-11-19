from app.repositories.insurance_repository import InsuranceRepository
from app.repositories.client_repository import ClientRepository
from app.services.audit_service import AuditService
from sqlalchemy.exc import IntegrityError
from datetime import date


class InsuranceService:
    """
    Service de gestion des assurances.
    Implémente la logique métier pour les contrats d'assurance.
    """

    def __init__(self):
        """Initialise le service avec les repositories nécessaires."""
        self.insurance_repo = InsuranceRepository()
        self.client_repo = ClientRepository()

    def get_all_insurances(self, page=1, per_page=20, filters=None):
        """
        Récupère toutes les assurances avec filtres optionnels.

        Args:
            page (int): Numéro de page
            per_page (int): Éléments par page
            filters (dict, optional): Filtres à appliquer

        Returns:
            Pagination: Résultats paginés
        """
        if filters:
            return self.insurance_repo.search_insurances(filters, page, per_page)

        return self.insurance_repo.paginate(page=page, per_page=per_page, order_by='start_date')

    def get_insurance_by_id(self, insurance_id):
        """
        Récupère une assurance par son ID.

        Args:
            insurance_id (int): ID de l'assurance

        Returns:
            Insurance: Instance de l'assurance

        Raises:
            ValueError: Si l'assurance n'existe pas
        """
        insurance = self.insurance_repo.get_by_id(insurance_id)

        if not insurance:
            raise ValueError(f"Insurance with ID {insurance_id} not found")

        return insurance

    def get_insurances_by_client(self, client_id, page=1, per_page=20):
        """
        Récupère toutes les assurances d'un client.

        Args:
            client_id (int): ID du client
            page (int): Numéro de page
            per_page (int): Éléments par page

        Returns:
            Pagination: Résultats paginés

        Raises:
            ValueError: Si le client n'existe pas
        """
        # Vérifier que le client existe
        client = self.client_repo.get_by_id(client_id)
        if not client:
            raise ValueError(f"Client with ID {client_id} not found")

        return self.insurance_repo.get_by_client(client_id, page, per_page)

    def create_insurance(self, insurance_data, user_id=None):
        """
        Crée une nouvelle assurance.

        Args:
            insurance_data (dict): Données de l'assurance
            user_id (int, optional): ID de l'utilisateur (pour audit)

        Returns:
            Insurance: Instance de l'assurance créée

        Raises:
            ValueError: Si validation échoue
        """
        # Validation métier : vérifier que le client existe
        client_id = insurance_data.get('client_id')
        client = self.client_repo.get_by_id(client_id)
        if not client:
            raise ValueError(f"Client with ID {client_id} not found")

        # Validation métier : vérifier l'unicité du numéro de police
        policy_number = insurance_data.get('policy_number')
        if self.insurance_repo.policy_number_exists(policy_number):
            raise ValueError(f"Policy number {policy_number} already exists")

        # Validation métier : vérifier que end_date > start_date
        start_date = insurance_data.get('start_date')
        end_date = insurance_data.get('end_date')

        if isinstance(start_date, str):
            start_date = date.fromisoformat(start_date)
        if isinstance(end_date, str):
            end_date = date.fromisoformat(end_date)

        if end_date <= start_date:
            raise ValueError("End date must be after start date")

        # Validation métier : montant positif
        amount = insurance_data.get('amount')
        if float(amount) <= 0:
            raise ValueError("Insurance amount must be positive")

        try:
            # Créer l'assurance via le repository
            insurance = self.insurance_repo.create(**insurance_data)

            # Audit : enregistrer la création
            if user_id:
                AuditService.log_create(
                    user_id=user_id,
                    entity_type='Insurance',
                    entity_id=insurance.id,
                    entity_data={
                        'policy_number': insurance.policy_number,
                        'type': insurance.type,
                        'client_id': insurance.client_id
                    }
                )

            return insurance

        except IntegrityError as e:
            raise ValueError(f"Database integrity error: {str(e)}")

    def update_insurance(self, insurance_id, insurance_data, user_id=None):
        """
        Met à jour une assurance existante.

        Args:
            insurance_id (int): ID de l'assurance
            insurance_data (dict): Nouvelles données
            user_id (int, optional): ID de l'utilisateur (pour audit)

        Returns:
            Insurance: Instance mise à jour

        Raises:
            ValueError: Si validation échoue
        """
        # Récupérer l'assurance
        insurance = self.get_insurance_by_id(insurance_id)

        # Sauvegarder l'état avant modification (pour audit)
        old_data = insurance.to_dict() if user_id else None

        # Validation : vérifier l'unicité du numéro de police si modifié
        if 'policy_number' in insurance_data:
            policy_number = insurance_data['policy_number']
            if self.insurance_repo.policy_number_exists(policy_number, exclude_id=insurance_id):
                raise ValueError(f"Policy number {policy_number} already exists")

        # Validation : vérifier que le client existe si modifié
        if 'client_id' in insurance_data:
            client_id = insurance_data['client_id']
            client = self.client_repo.get_by_id(client_id)
            if not client:
                raise ValueError(f"Client with ID {client_id} not found")

        # Validation : dates cohérentes
        start_date = insurance_data.get('start_date', insurance.start_date)
        end_date = insurance_data.get('end_date', insurance.end_date)

        if isinstance(start_date, str):
            start_date = date.fromisoformat(start_date)
        if isinstance(end_date, str):
            end_date = date.fromisoformat(end_date)

        if end_date <= start_date:
            raise ValueError("End date must be after start date")

        # Validation : montant positif si modifié
        if 'amount' in insurance_data:
            amount = insurance_data['amount']
            if float(amount) <= 0:
                raise ValueError("Insurance amount must be positive")

        try:
            # Mettre à jour via le repository
            updated_insurance = self.insurance_repo.update(insurance, **insurance_data)

            # Audit : enregistrer la modification
            if user_id:
                AuditService.log_update(
                    user_id=user_id,
                    entity_type='Insurance',
                    entity_id=insurance_id,
                    old_data=old_data,
                    new_data=updated_insurance.to_dict()
                )

            return updated_insurance

        except IntegrityError as e:
            raise ValueError(f"Database integrity error: {str(e)}")

    def delete_insurance(self, insurance_id, user_id=None):
        """
        Supprime une assurance.

        Args:
            insurance_id (int): ID de l'assurance
            user_id (int, optional): ID de l'utilisateur (pour audit)

        Returns:
            bool: True si succès

        Raises:
            ValueError: Si assurance introuvable
        """
        # Récupérer l'assurance
        insurance = self.get_insurance_by_id(insurance_id)

        # Sauvegarder les données avant suppression (pour audit)
        insurance_data = insurance.to_dict() if user_id else None

        try:
            # Supprimer via le repository
            self.insurance_repo.delete(insurance)

            # Audit : enregistrer la suppression
            if user_id:
                AuditService.log_delete(
                    user_id=user_id,
                    entity_type='Insurance',
                    entity_id=insurance_id,
                    entity_data=insurance_data
                )

            return True

        except IntegrityError as e:
            raise ValueError(f"Cannot delete insurance: {str(e)}")

    def get_expiring_soon(self, days=30, page=1, per_page=20):
        """
        Récupère les assurances qui expirent bientôt.

        Args:
            days (int): Nombre de jours avant expiration
            page (int): Numéro de page
            per_page (int): Éléments par page

        Returns:
            Pagination: Résultats paginés
        """
        return self.insurance_repo.get_expiring_soon(days, page, per_page)

    def get_statistics(self, branch_id=None):
        """
        Récupère des statistiques sur les assurances.

        Args:
            branch_id (int, optional): Filtrer par branche

        Returns:
            dict: Statistiques
        """
        if branch_id:
            return self.insurance_repo.get_statistics_by_branch(branch_id)

        # Statistiques globales
        from app.models import Insurance

        total = self.insurance_repo.count()
        active = self.insurance_repo.count_by_status(Insurance.STATUS_ACTIVE)
        expired = self.insurance_repo.count_by_status(Insurance.STATUS_EXPIRED)
        cancelled = self.insurance_repo.count_by_status(Insurance.STATUS_CANCELLED)

        by_type = {}
        for ins_type in Insurance.TYPES:
            by_type[ins_type] = self.insurance_repo.count_by_type(ins_type)

        return {
            'total': total,
            'active': active,
            'expired': expired,
            'cancelled': cancelled,
            'by_type': by_type
        }
