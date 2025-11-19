from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

# Instance SQLAlchemy initialisée dans __init__.py via le factory pattern
db = SQLAlchemy()


class TimestampMixin:
    """
    Mixin pour ajouter automatiquement les timestamps created_at et updated_at.
    Un mixin est une classe réutilisable qui ajoute des fonctionnalités communes.
    """
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)


class Branch(db.Model):
    """
    Modèle représentant une entité/branche d'INTIA.
    Les branches sont en lecture seule pour les utilisateurs (données de référence).
    """
    __tablename__ = 'branches'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    code = db.Column(db.String(10), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    # Relations : une branche a plusieurs clients, utilisateurs et assurances
    clients = db.relationship('Client', backref='branch', lazy='dynamic', cascade='all, delete-orphan')
    users = db.relationship('User', backref='branch', lazy='dynamic', cascade='all, delete-orphan')
    insurances = db.relationship('Insurance', backref='branch', lazy='dynamic', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Branch {self.name}>'

    def to_dict(self):
        """Convertit l'objet en dictionnaire pour la sérialisation JSON."""
        return {
            'id': self.id,
            'name': self.name,
            'code': self.code,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Client(TimestampMixin, db.Model):
    """
    Modèle représentant un client d'INTIA.
    Contient les informations personnelles et l'affiliation à une branche.
    """
    __tablename__ = 'clients'

    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(20), nullable=True)
    address = db.Column(db.Text, nullable=True)

    # Clé étrangère vers la branche (Many-to-One)
    branch_id = db.Column(db.Integer, db.ForeignKey('branches.id'), nullable=False)

    # Relations : un client peut avoir plusieurs assurances
    insurances = db.relationship('Insurance', backref='client', lazy='dynamic', cascade='all, delete-orphan')

    # Index composé pour optimiser les recherches par nom
    __table_args__ = (
        db.Index('idx_client_name', 'last_name', 'first_name'),
    )

    def __repr__(self):
        return f'<Client {self.first_name} {self.last_name}>'

    def to_dict(self, include_insurances=False):
        """
        Convertit l'objet en dictionnaire pour la sérialisation JSON.

        Args:
            include_insurances (bool): Inclure la liste des assurances du client

        Returns:
            dict: Représentation dictionnaire du client
        """
        data = {
            'id': self.id,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'email': self.email,
            'phone': self.phone,
            'address': self.address,
            'branch_id': self.branch_id,
            'branch': self.branch.to_dict() if self.branch else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

        if include_insurances:
            data['insurances'] = [ins.to_dict(include_client=False) for ins in self.insurances.all()]

        return data


class Insurance(TimestampMixin, db.Model):
    """
    Modèle représentant un contrat d'assurance.
    Lié à un client et une branche.
    """
    __tablename__ = 'insurances'

    # Types d'assurance possibles
    TYPE_AUTO = 'auto'
    TYPE_HOME = 'home'
    TYPE_HEALTH = 'health'
    TYPE_LIFE = 'life'
    TYPE_TRAVEL = 'travel'

    TYPES = [TYPE_AUTO, TYPE_HOME, TYPE_HEALTH, TYPE_LIFE, TYPE_TRAVEL]

    # Statuts possibles
    STATUS_ACTIVE = 'active'
    STATUS_EXPIRED = 'expired'
    STATUS_CANCELLED = 'cancelled'
    STATUS_SUSPENDED = 'suspended'

    STATUSES = [STATUS_ACTIVE, STATUS_EXPIRED, STATUS_CANCELLED, STATUS_SUSPENDED]

    id = db.Column(db.Integer, primary_key=True)
    policy_number = db.Column(db.String(50), unique=True, nullable=False, index=True)
    type = db.Column(db.String(50), nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), nullable=False, default=STATUS_ACTIVE)

    # Clés étrangères
    client_id = db.Column(db.Integer, db.ForeignKey('clients.id'), nullable=False)
    branch_id = db.Column(db.Integer, db.ForeignKey('branches.id'), nullable=False)

    # Index composés pour optimiser les recherches fréquentes
    __table_args__ = (
        db.Index('idx_insurance_status_type', 'status', 'type'),
        db.Index('idx_insurance_dates', 'start_date', 'end_date'),
    )

    def __repr__(self):
        return f'<Insurance {self.policy_number}>'

    def to_dict(self, include_client=True):
        """
        Convertit l'objet en dictionnaire pour la sérialisation JSON.

        Args:
            include_client (bool): Inclure les informations du client

        Returns:
            dict: Représentation dictionnaire de l'assurance
        """
        data = {
            'id': self.id,
            'policy_number': self.policy_number,
            'type': self.type,
            'amount': float(self.amount),
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'status': self.status,
            'client_id': self.client_id,
            'branch_id': self.branch_id,
            'branch': self.branch.to_dict() if self.branch else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

        if include_client and self.client:
            data['client'] = self.client.to_dict(include_insurances=False)

        return data


class User(TimestampMixin, db.Model):
    """
    Modèle représentant un utilisateur de l'application.
    Gère l'authentification et l'autorisation.
    """
    __tablename__ = 'users'

    # Rôles possibles
    ROLE_ADMIN = 'admin'
    ROLE_MANAGER = 'manager'
    ROLE_USER = 'user'

    ROLES = [ROLE_ADMIN, ROLE_MANAGER, ROLE_USER]

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default=ROLE_USER)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    # Clé étrangère vers la branche
    branch_id = db.Column(db.Integer, db.ForeignKey('branches.id'), nullable=False)

    # Relations
    audit_logs = db.relationship('AuditLog', backref='user', lazy='dynamic', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<User {self.username}>'

    def set_password(self, password):
        """
        Hash le mot de passe avec bcrypt via werkzeug.
        Utilise un algorithme sécurisé avec salt automatique.

        Args:
            password (str): Mot de passe en clair
        """
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """
        Vérifie si le mot de passe fourni correspond au hash stocké.

        Args:
            password (str): Mot de passe en clair à vérifier

        Returns:
            bool: True si le mot de passe est correct, False sinon
        """
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        """Convertit l'objet en dictionnaire pour la sérialisation JSON."""
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'role': self.role,
            'is_active': self.is_active,
            'branch_id': self.branch_id,
            'branch': self.branch.to_dict() if self.branch else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class AuditLog(db.Model):
    """
    Modèle pour la traçabilité des opérations CRUD.
    Enregistre qui a fait quoi et quand.
    """
    __tablename__ = 'audit_logs'

    # Actions possibles
    ACTION_CREATE = 'CREATE'
    ACTION_UPDATE = 'UPDATE'
    ACTION_DELETE = 'DELETE'
    ACTION_READ = 'READ'
    ACTION_LOGIN = 'LOGIN'
    ACTION_LOGOUT = 'LOGOUT'

    ACTIONS = [ACTION_CREATE, ACTION_UPDATE, ACTION_DELETE, ACTION_READ, ACTION_LOGIN, ACTION_LOGOUT]

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    action = db.Column(db.String(50), nullable=False)
    entity_type = db.Column(db.String(50), nullable=False)  # 'Client', 'Insurance', etc.
    entity_id = db.Column(db.Integer, nullable=True)  # ID de l'entité concernée
    details = db.Column(db.Text, nullable=True)  # JSON avec détails supplémentaires
    timestamp = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)

    # Index pour optimiser les recherches d'audit
    __table_args__ = (
        db.Index('idx_audit_user_action', 'user_id', 'action'),
        db.Index('idx_audit_entity', 'entity_type', 'entity_id'),
    )

    def __repr__(self):
        return f'<AuditLog {self.action} on {self.entity_type}#{self.entity_id}>'

    def to_dict(self):
        """Convertit l'objet en dictionnaire pour la sérialisation JSON."""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'user': self.user.username if self.user else None,
            'action': self.action,
            'entity_type': self.entity_type,
            'entity_id': self.entity_id,
            'details': self.details,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None
        }
