from app.models import User, db
from app.services.audit_service import AuditService
from flask_jwt_extended import create_access_token, create_refresh_token
from sqlalchemy.exc import IntegrityError


class AuthService:
    """
    Service de gestion de l'authentification et des utilisateurs.
    Gère l'inscription, la connexion, et la gestion des tokens JWT.
    """

    @staticmethod
    def register_user(user_data):
        """
        Enregistre un nouvel utilisateur.

        Args:
            user_data (dict): {
                'username': str,
                'email': str,
                'password': str,
                'branch_id': int,
                'role': str (optional)
            }

        Returns:
            User: Instance de l'utilisateur créé

        Raises:
            ValueError: Si username ou email déjà existant
        """
        # Vérifier l'unicité du username
        if User.query.filter_by(username=user_data.get('username')).first():
            raise ValueError(f"Username '{user_data.get('username')}' already exists")

        # Vérifier l'unicité de l'email
        if User.query.filter_by(email=user_data.get('email')).first():
            raise ValueError(f"Email '{user_data.get('email')}' already exists")

        try:
            # Créer l'utilisateur
            user = User(
                username=user_data['username'],
                email=user_data['email'],
                branch_id=user_data['branch_id'],
                role=user_data.get('role', User.ROLE_USER),
                is_active=True
            )

            # Hash du mot de passe
            user.set_password(user_data['password'])

            db.session.add(user)
            db.session.commit()

            return user

        except IntegrityError as e:
            db.session.rollback()
            raise ValueError(f"Database integrity error: {str(e)}")

    @staticmethod
    def authenticate_user(username, password):
        """
        Authentifie un utilisateur par username et mot de passe.

        Args:
            username (str): Nom d'utilisateur
            password (str): Mot de passe en clair

        Returns:
            User: Instance de l'utilisateur si authentification réussie

        Raises:
            ValueError: Si authentification échoue
        """
        # Récupérer l'utilisateur par username
        user = User.query.filter_by(username=username).first()

        # Vérifier que l'utilisateur existe
        if not user:
            raise ValueError("Invalid username or password")

        # Vérifier que l'utilisateur est actif
        if not user.is_active:
            raise ValueError("User account is inactive")

        # Vérifier le mot de passe
        if not user.check_password(password):
            raise ValueError("Invalid username or password")

        return user

    @staticmethod
    def generate_tokens(user):
        """
        Génère les tokens JWT (access et refresh) pour un utilisateur.

        Args:
            user (User): Instance de l'utilisateur

        Returns:
            dict: {
                'access_token': str,
                'refresh_token': str,
                'user': dict
            }
        """
        # Créer l'identity pour le JWT (informations utilisateur)
        identity = {
            'id': user.id,
            'username': user.username,
            'role': user.role,
            'branch_id': user.branch_id
        }

        # Générer les tokens
        access_token = create_access_token(identity=identity)
        refresh_token = create_refresh_token(identity=identity)

        return {
            'access_token': access_token,
            'refresh_token': refresh_token,
            'user': user.to_dict()
        }

    @staticmethod
    def login(username, password):
        """
        Processus complet de connexion : authentification + génération tokens.

        Args:
            username (str): Nom d'utilisateur
            password (str): Mot de passe

        Returns:
            dict: {
                'access_token': str,
                'refresh_token': str,
                'user': dict
            }

        Raises:
            ValueError: Si authentification échoue
        """
        # Authentifier l'utilisateur
        user = AuthService.authenticate_user(username, password)

        # Enregistrer la connexion dans l'audit
        AuditService.log_login(user_id=user.id)

        # Générer et retourner les tokens
        return AuthService.generate_tokens(user)

    @staticmethod
    def get_user_by_id(user_id):
        """
        Récupère un utilisateur par son ID.

        Args:
            user_id (int): ID de l'utilisateur

        Returns:
            User: Instance de l'utilisateur

        Raises:
            ValueError: Si utilisateur introuvable
        """
        user = User.query.get(user_id)

        if not user:
            raise ValueError(f"User with ID {user_id} not found")

        return user

    @staticmethod
    def get_user_by_username(username):
        """
        Récupère un utilisateur par son nom d'utilisateur.

        Args:
            username (str): Nom d'utilisateur

        Returns:
            User: Instance de l'utilisateur ou None
        """
        return User.query.filter_by(username=username).first()

    @staticmethod
    def update_user(user_id, user_data, admin_user_id=None):
        """
        Met à jour un utilisateur.

        Args:
            user_id (int): ID de l'utilisateur à mettre à jour
            user_data (dict): Nouvelles données
            admin_user_id (int, optional): ID de l'administrateur effectuant la modification

        Returns:
            User: Instance mise à jour

        Raises:
            ValueError: Si utilisateur introuvable ou validation échoue
        """
        user = AuthService.get_user_by_id(user_id)

        # Vérifier l'unicité du username si modifié
        if 'username' in user_data and user_data['username'] != user.username:
            if User.query.filter_by(username=user_data['username']).first():
                raise ValueError(f"Username '{user_data['username']}' already exists")

        # Vérifier l'unicité de l'email si modifié
        if 'email' in user_data and user_data['email'] != user.email:
            if User.query.filter_by(email=user_data['email']).first():
                raise ValueError(f"Email '{user_data['email']}' already exists")

        try:
            # Mettre à jour les champs
            if 'username' in user_data:
                user.username = user_data['username']
            if 'email' in user_data:
                user.email = user_data['email']
            if 'branch_id' in user_data:
                user.branch_id = user_data['branch_id']
            if 'role' in user_data:
                user.role = user_data['role']
            if 'is_active' in user_data:
                user.is_active = user_data['is_active']
            if 'password' in user_data:
                user.set_password(user_data['password'])

            db.session.commit()

            # Audit
            if admin_user_id:
                AuditService.log_update(
                    user_id=admin_user_id,
                    entity_type='User',
                    entity_id=user_id,
                    new_data={'username': user.username, 'role': user.role}
                )

            return user

        except IntegrityError as e:
            db.session.rollback()
            raise ValueError(f"Database integrity error: {str(e)}")

    @staticmethod
    def change_password(user_id, old_password, new_password):
        """
        Change le mot de passe d'un utilisateur.

        Args:
            user_id (int): ID de l'utilisateur
            old_password (str): Ancien mot de passe
            new_password (str): Nouveau mot de passe

        Returns:
            bool: True si succès

        Raises:
            ValueError: Si ancien mot de passe incorrect
        """
        user = AuthService.get_user_by_id(user_id)

        # Vérifier l'ancien mot de passe
        if not user.check_password(old_password):
            raise ValueError("Current password is incorrect")

        # Définir le nouveau mot de passe
        user.set_password(new_password)
        db.session.commit()

        # Audit
        AuditService.log_action(
            user_id=user_id,
            action='UPDATE',
            entity_type='User',
            entity_id=user_id,
            details={'action': 'password_changed'}
        )

        return True

    @staticmethod
    def deactivate_user(user_id, admin_user_id):
        """
        Désactive un utilisateur.

        Args:
            user_id (int): ID de l'utilisateur à désactiver
            admin_user_id (int): ID de l'administrateur

        Returns:
            User: Instance de l'utilisateur désactivé
        """
        user = AuthService.get_user_by_id(user_id)
        user.is_active = False
        db.session.commit()

        # Audit
        AuditService.log_action(
            user_id=admin_user_id,
            action='UPDATE',
            entity_type='User',
            entity_id=user_id,
            details={'action': 'user_deactivated'}
        )

        return user

    @staticmethod
    def activate_user(user_id, admin_user_id):
        """
        Active un utilisateur.

        Args:
            user_id (int): ID de l'utilisateur à activer
            admin_user_id (int): ID de l'administrateur

        Returns:
            User: Instance de l'utilisateur activé
        """
        user = AuthService.get_user_by_id(user_id)
        user.is_active = True
        db.session.commit()

        # Audit
        AuditService.log_action(
            user_id=admin_user_id,
            action='UPDATE',
            entity_type='User',
            entity_id=user_id,
            details={'action': 'user_activated'}
        )

        return user
