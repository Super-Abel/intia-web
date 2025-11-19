import json
from app.models import db, AuditLog
from datetime import datetime


class AuditService:
    """
    Service de gestion de l'audit et de la traçabilité.
    Enregistre toutes les opérations CRUD importantes.

    Ce service implémente le pattern Service Layer pour centraliser
    la logique métier liée à l'audit et la séparer des contrôleurs.
    """

    @staticmethod
    def log_action(user_id, action, entity_type, entity_id=None, details=None):
        """
        Enregistre une action dans le journal d'audit.

        Args:
            user_id (int): ID de l'utilisateur effectuant l'action
            action (str): Type d'action (CREATE, UPDATE, DELETE, etc.)
            entity_type (str): Type d'entité concernée ('Client', 'Insurance', etc.)
            entity_id (int, optional): ID de l'entité concernée
            details (dict, optional): Détails supplémentaires à logger

        Returns:
            AuditLog: Instance du log créé

        Exemple:
            AuditService.log_action(
                user_id=1,
                action='CREATE',
                entity_type='Client',
                entity_id=42,
                details={'name': 'John Doe', 'email': 'john@example.com'}
            )
        """
        try:
            # Convertir les détails en JSON s'ils sont fournis
            details_json = None
            if details:
                details_json = json.dumps(details, default=str)

            # Créer l'entrée d'audit
            audit_log = AuditLog(
                user_id=user_id,
                action=action,
                entity_type=entity_type,
                entity_id=entity_id,
                details=details_json,
                timestamp=datetime.utcnow()
            )

            db.session.add(audit_log)
            db.session.commit()

            return audit_log

        except Exception as e:
            # En cas d'erreur, on rollback mais on ne bloque pas l'opération principale
            # L'audit ne doit pas empêcher les opérations métier
            db.session.rollback()
            print(f"Erreur lors de l'audit: {str(e)}")
            return None

    @staticmethod
    def log_create(user_id, entity_type, entity_id, entity_data=None):
        """
        Log une création d'entité.

        Args:
            user_id (int): ID de l'utilisateur
            entity_type (str): Type d'entité
            entity_id (int): ID de l'entité créée
            entity_data (dict, optional): Données de l'entité créée

        Returns:
            AuditLog: Instance du log créé
        """
        return AuditService.log_action(
            user_id=user_id,
            action=AuditLog.ACTION_CREATE,
            entity_type=entity_type,
            entity_id=entity_id,
            details=entity_data
        )

    @staticmethod
    def log_update(user_id, entity_type, entity_id, old_data=None, new_data=None):
        """
        Log une mise à jour d'entité.

        Args:
            user_id (int): ID de l'utilisateur
            entity_type (str): Type d'entité
            entity_id (int): ID de l'entité modifiée
            old_data (dict, optional): Données avant modification
            new_data (dict, optional): Données après modification

        Returns:
            AuditLog: Instance du log créé
        """
        details = {}
        if old_data:
            details['old'] = old_data
        if new_data:
            details['new'] = new_data

        return AuditService.log_action(
            user_id=user_id,
            action=AuditLog.ACTION_UPDATE,
            entity_type=entity_type,
            entity_id=entity_id,
            details=details if details else None
        )

    @staticmethod
    def log_delete(user_id, entity_type, entity_id, entity_data=None):
        """
        Log une suppression d'entité.

        Args:
            user_id (int): ID de l'utilisateur
            entity_type (str): Type d'entité
            entity_id (int): ID de l'entité supprimée
            entity_data (dict, optional): Données de l'entité avant suppression

        Returns:
            AuditLog: Instance du log créé
        """
        return AuditService.log_action(
            user_id=user_id,
            action=AuditLog.ACTION_DELETE,
            entity_type=entity_type,
            entity_id=entity_id,
            details=entity_data
        )

    @staticmethod
    def log_login(user_id, details=None):
        """
        Log une connexion utilisateur.

        Args:
            user_id (int): ID de l'utilisateur
            details (dict, optional): Détails supplémentaires (IP, user agent, etc.)

        Returns:
            AuditLog: Instance du log créé
        """
        return AuditService.log_action(
            user_id=user_id,
            action=AuditLog.ACTION_LOGIN,
            entity_type='User',
            entity_id=user_id,
            details=details
        )

    @staticmethod
    def log_logout(user_id, details=None):
        """
        Log une déconnexion utilisateur.

        Args:
            user_id (int): ID de l'utilisateur
            details (dict, optional): Détails supplémentaires

        Returns:
            AuditLog: Instance du log créé
        """
        return AuditService.log_action(
            user_id=user_id,
            action=AuditLog.ACTION_LOGOUT,
            entity_type='User',
            entity_id=user_id,
            details=details
        )

    @staticmethod
    def get_user_activity(user_id, limit=50):
        """
        Récupère l'historique d'activité d'un utilisateur.

        Args:
            user_id (int): ID de l'utilisateur
            limit (int): Nombre maximum de logs à retourner

        Returns:
            list: Liste des logs d'audit
        """
        return AuditLog.query.filter_by(user_id=user_id)\
            .order_by(AuditLog.timestamp.desc())\
            .limit(limit)\
            .all()

    @staticmethod
    def get_entity_history(entity_type, entity_id, limit=50):
        """
        Récupère l'historique des modifications d'une entité.

        Args:
            entity_type (str): Type d'entité
            entity_id (int): ID de l'entité
            limit (int): Nombre maximum de logs à retourner

        Returns:
            list: Liste des logs d'audit

        Exemple:
            history = AuditService.get_entity_history('Client', 42)
        """
        return AuditLog.query.filter_by(
            entity_type=entity_type,
            entity_id=entity_id
        ).order_by(AuditLog.timestamp.desc())\
            .limit(limit)\
            .all()

    @staticmethod
    def get_recent_activity(limit=100):
        """
        Récupère l'activité récente sur l'application.

        Args:
            limit (int): Nombre maximum de logs à retourner

        Returns:
            list: Liste des logs d'audit
        """
        return AuditLog.query.order_by(AuditLog.timestamp.desc())\
            .limit(limit)\
            .all()

    @staticmethod
    def cleanup_old_logs(days=365):
        """
        Supprime les logs d'audit plus anciens que N jours.
        À exécuter périodiquement pour éviter une croissance infinie de la table.

        Args:
            days (int): Nombre de jours à conserver

        Returns:
            int: Nombre de logs supprimés
        """
        from datetime import timedelta

        cutoff_date = datetime.utcnow() - timedelta(days=days)

        try:
            deleted = AuditLog.query.filter(AuditLog.timestamp < cutoff_date).delete()
            db.session.commit()
            return deleted
        except Exception as e:
            db.session.rollback()
            print(f"Erreur lors du nettoyage des logs: {str(e)}")
            return 0
