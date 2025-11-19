from app.models import Insurance
from app.repositories.base_repository import BaseRepository
from datetime import date, datetime
from sqlalchemy import and_, or_


class InsuranceRepository(BaseRepository):
    """
    Repository spécialisé pour les assurances.
    Hérite de BaseRepository et ajoute des méthodes métier spécifiques.
    """

    def __init__(self):
        """Initialise le repository avec le modèle Insurance."""
        super().__init__(Insurance)

    def get_by_policy_number(self, policy_number):
        """
        Récupère une assurance par son numéro de police (unique).

        Args:
            policy_number (str): Numéro de police

        Returns:
            Insurance: Instance de l'assurance ou None
        """
        return self.get_by(policy_number=policy_number)

    def get_by_client(self, client_id, page=1, per_page=20):
        """
        Récupère toutes les assurances d'un client.

        Args:
            client_id (int): ID du client
            page (int): Numéro de page
            per_page (int): Éléments par page

        Returns:
            Pagination: Résultats paginés
        """
        return self.paginate(
            page=page,
            per_page=per_page,
            filters={'client_id': client_id},
            order_by='start_date'
        )

    def get_by_branch(self, branch_id, page=1, per_page=20):
        """
        Récupère toutes les assurances d'une branche.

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
            order_by='start_date'
        )

    def get_by_status(self, status, page=1, per_page=20):
        """
        Récupère les assurances par statut.

        Args:
            status (str): Statut recherché ('active', 'expired', etc.)
            page (int): Numéro de page
            per_page (int): Éléments par page

        Returns:
            Pagination: Résultats paginés
        """
        return self.paginate(
            page=page,
            per_page=per_page,
            filters={'status': status},
            order_by='start_date'
        )

    def get_by_type(self, insurance_type, page=1, per_page=20):
        """
        Récupère les assurances par type.

        Args:
            insurance_type (str): Type d'assurance ('auto', 'home', etc.)
            page (int): Numéro de page
            per_page (int): Éléments par page

        Returns:
            Pagination: Résultats paginés
        """
        return self.paginate(
            page=page,
            per_page=per_page,
            filters={'type': insurance_type},
            order_by='start_date'
        )

    def get_active_insurances(self, page=1, per_page=20):
        """
        Récupère toutes les assurances actives.

        Args:
            page (int): Numéro de page
            per_page (int): Éléments par page

        Returns:
            Pagination: Résultats paginés
        """
        return self.get_by_status(Insurance.STATUS_ACTIVE, page, per_page)

    def get_expiring_soon(self, days=30, page=1, per_page=20):
        """
        Récupère les assurances qui expirent dans les N prochains jours.
        Utile pour les notifications et relances.

        Args:
            days (int): Nombre de jours avant expiration
            page (int): Numéro de page
            per_page (int): Éléments par page

        Returns:
            Pagination: Résultats paginés
        """
        from datetime import timedelta

        today = date.today()
        end_date = today + timedelta(days=days)

        # Assurances actives qui expirent entre aujourd'hui et N jours
        query = Insurance.query.filter(
            and_(
                Insurance.status == Insurance.STATUS_ACTIVE,
                Insurance.end_date >= today,
                Insurance.end_date <= end_date
            )
        ).order_by(Insurance.end_date)

        return query.paginate(page=page, per_page=per_page, error_out=False)

    def get_expired_insurances(self, page=1, per_page=20):
        """
        Récupère les assurances expirées.

        Args:
            page (int): Numéro de page
            per_page (int): Éléments par page

        Returns:
            Pagination: Résultats paginés
        """
        today = date.today()

        query = Insurance.query.filter(
            and_(
                Insurance.end_date < today,
                Insurance.status == Insurance.STATUS_ACTIVE
            )
        ).order_by(Insurance.end_date.desc())

        return query.paginate(page=page, per_page=per_page, error_out=False)

    def search_insurances(self, filters_dict, page=1, per_page=20):
        """
        Recherche avancée d'assurances avec filtres multiples.

        Args:
            filters_dict (dict): Dictionnaire de filtres {
                'type': str,
                'status': str,
                'branch_id': int,
                'client_id': int,
                'min_amount': float,
                'max_amount': float,
                'start_date_from': date,
                'start_date_to': date
            }
            page (int): Numéro de page
            per_page (int): Éléments par page

        Returns:
            Pagination: Résultats paginés

        Exemple:
            filters = {'type': 'auto', 'status': 'active', 'min_amount': 1000}
            results = insurance_repo.search_insurances(filters, page=1)
        """
        query = Insurance.query

        # Filtre par type
        if 'type' in filters_dict and filters_dict['type']:
            query = query.filter(Insurance.type == filters_dict['type'])

        # Filtre par statut
        if 'status' in filters_dict and filters_dict['status']:
            query = query.filter(Insurance.status == filters_dict['status'])

        # Filtre par branche
        if 'branch_id' in filters_dict and filters_dict['branch_id']:
            query = query.filter(Insurance.branch_id == filters_dict['branch_id'])

        # Filtre par client
        if 'client_id' in filters_dict and filters_dict['client_id']:
            query = query.filter(Insurance.client_id == filters_dict['client_id'])

        # Filtre par montant minimum
        if 'min_amount' in filters_dict and filters_dict['min_amount']:
            query = query.filter(Insurance.amount >= filters_dict['min_amount'])

        # Filtre par montant maximum
        if 'max_amount' in filters_dict and filters_dict['max_amount']:
            query = query.filter(Insurance.amount <= filters_dict['max_amount'])

        # Filtre par date de début (à partir de)
        if 'start_date_from' in filters_dict and filters_dict['start_date_from']:
            query = query.filter(Insurance.start_date >= filters_dict['start_date_from'])

        # Filtre par date de début (jusqu'à)
        if 'start_date_to' in filters_dict and filters_dict['start_date_to']:
            query = query.filter(Insurance.start_date <= filters_dict['start_date_to'])

        # Tri par date de début (plus récent en premier)
        query = query.order_by(Insurance.start_date.desc())

        return query.paginate(page=page, per_page=per_page, error_out=False)

    def policy_number_exists(self, policy_number, exclude_id=None):
        """
        Vérifie si un numéro de police existe déjà.

        Args:
            policy_number (str): Numéro de police à vérifier
            exclude_id (int): ID à exclure (pour update)

        Returns:
            bool: True si existe, False sinon
        """
        query = Insurance.query.filter_by(policy_number=policy_number)

        if exclude_id:
            query = query.filter(Insurance.id != exclude_id)

        return query.first() is not None

    def count_by_status(self, status):
        """
        Compte les assurances par statut.

        Args:
            status (str): Statut à compter

        Returns:
            int: Nombre d'assurances
        """
        return self.count(filters={'status': status})

    def count_by_type(self, insurance_type):
        """
        Compte les assurances par type.

        Args:
            insurance_type (str): Type à compter

        Returns:
            int: Nombre d'assurances
        """
        return self.count(filters={'type': insurance_type})

    def get_statistics_by_branch(self, branch_id):
        """
        Récupère des statistiques sur les assurances d'une branche.

        Args:
            branch_id (int): ID de la branche

        Returns:
            dict: Statistiques {
                'total': int,
                'active': int,
                'expired': int,
                'by_type': dict
            }
        """
        from sqlalchemy import func

        total = self.count(filters={'branch_id': branch_id})

        active = Insurance.query.filter_by(
            branch_id=branch_id,
            status=Insurance.STATUS_ACTIVE
        ).count()

        expired = Insurance.query.filter_by(
            branch_id=branch_id,
            status=Insurance.STATUS_EXPIRED
        ).count()

        # Statistiques par type
        by_type = {}
        for ins_type in Insurance.TYPES:
            count = Insurance.query.filter_by(
                branch_id=branch_id,
                type=ins_type
            ).count()
            by_type[ins_type] = count

        return {
            'total': total,
            'active': active,
            'expired': expired,
            'by_type': by_type
        }
