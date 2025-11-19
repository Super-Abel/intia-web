from marshmallow import Schema, fields, validate, validates, ValidationError, post_load
from datetime import date


class BranchSchema(Schema):
    """
    Schéma de validation pour les branches/entités.
    Utilisé principalement pour la lecture (les branches ne sont pas modifiables).
    """
    id = fields.Int(dump_only=True)  # dump_only = seulement en sortie, pas en entrée
    name = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    code = fields.Str(required=True, validate=validate.Length(min=2, max=10))
    created_at = fields.DateTime(dump_only=True)

    class Meta:
        # ordered=True pour garantir l'ordre des champs dans la sérialisation
        ordered = True


class ClientSchema(Schema):
    """
    Schéma de validation pour les clients.
    Valide les données en entrée et formate les données en sortie.
    """
    id = fields.Int(dump_only=True)
    first_name = fields.Str(
        required=True,
        validate=validate.Length(min=2, max=100),
        error_messages={'required': 'Le prénom est obligatoire'}
    )
    last_name = fields.Str(
        required=True,
        validate=validate.Length(min=2, max=100),
        error_messages={'required': 'Le nom est obligatoire'}
    )
    email = fields.Email(
        required=True,
        validate=validate.Length(max=120),
        error_messages={'required': 'L\'email est obligatoire', 'invalid': 'Format d\'email invalide'}
    )
    phone = fields.Str(
        allow_none=True,
        validate=validate.Length(max=20)
    )
    address = fields.Str(allow_none=True)
    branch_id = fields.Int(
        required=True,
        error_messages={'required': 'La branche est obligatoire'}
    )

    # Champs en lecture seule, calculés automatiquement
    created_at = fields.DateTime(dump_only=True)
    updated_at = fields.DateTime(dump_only=True)

    # Nested schema pour inclure les informations de la branche
    branch = fields.Nested(BranchSchema, dump_only=True)

    # Nested schema pour inclure les assurances (optionnel)
    insurances = fields.List(fields.Nested(lambda: InsuranceSchema(exclude=['client'])), dump_only=True)

    class Meta:
        ordered = True


class ClientCreateSchema(Schema):
    """
    Schéma simplifié pour la création de client.
    N'inclut que les champs nécessaires à la création.
    """
    first_name = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    last_name = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    email = fields.Email(required=True, validate=validate.Length(max=120))
    phone = fields.Str(allow_none=True, validate=validate.Length(max=20))
    address = fields.Str(allow_none=True)
    branch_id = fields.Int(required=True)


class ClientUpdateSchema(Schema):
    """
    Schéma pour la mise à jour de client.
    Tous les champs sont optionnels (update partiel possible).
    """
    first_name = fields.Str(validate=validate.Length(min=2, max=100))
    last_name = fields.Str(validate=validate.Length(min=2, max=100))
    email = fields.Email(validate=validate.Length(max=120))
    phone = fields.Str(allow_none=True, validate=validate.Length(max=20))
    address = fields.Str(allow_none=True)
    branch_id = fields.Int()


class InsuranceSchema(Schema):
    """
    Schéma de validation pour les assurances.
    Inclut des validations métier (dates, montants, etc.).
    """
    # Types d'assurance valides
    VALID_TYPES = ['auto', 'home', 'health', 'life', 'travel']

    # Statuts valides
    VALID_STATUSES = ['active', 'expired', 'cancelled', 'suspended']

    id = fields.Int(dump_only=True)
    policy_number = fields.Str(
        required=True,
        validate=validate.Length(min=5, max=50),
        error_messages={'required': 'Le numéro de police est obligatoire'}
    )
    type = fields.Str(
        required=True,
        validate=validate.OneOf(VALID_TYPES),
        error_messages={
            'required': 'Le type d\'assurance est obligatoire',
            'validator_failed': f'Type invalide. Types valides: {", ".join(VALID_TYPES)}'
        }
    )
    amount = fields.Decimal(
        required=True,
        places=2,
        as_string=False,
        validate=validate.Range(min=0),
        error_messages={'required': 'Le montant est obligatoire'}
    )
    start_date = fields.Date(
        required=True,
        error_messages={'required': 'La date de début est obligatoire'}
    )
    end_date = fields.Date(
        required=True,
        error_messages={'required': 'La date de fin est obligatoire'}
    )
    status = fields.Str(
        validate=validate.OneOf(VALID_STATUSES),
        load_default='active'
    )
    client_id = fields.Int(
        required=True,
        error_messages={'required': 'Le client est obligatoire'}
    )
    branch_id = fields.Int(
        required=True,
        error_messages={'required': 'La branche est obligatoire'}
    )

    # Champs en lecture seule
    created_at = fields.DateTime(dump_only=True)
    updated_at = fields.DateTime(dump_only=True)

    # Nested schemas pour les relations
    branch = fields.Nested(BranchSchema, dump_only=True)
    client = fields.Nested(lambda: ClientSchema(exclude=['insurances']), dump_only=True)

    @validates('end_date')
    def validate_end_date(self, value):
        """
        Validation personnalisée : la date de fin doit être après la date de début.
        Cette méthode est appelée automatiquement par Marshmallow.
        """
        # Récupérer la date de début depuis le contexte de validation
        start_date = self.context.get('start_date')

        # Si on a accès à la date de début, vérifier qu'elle est avant la date de fin
        if start_date and value <= start_date:
            raise ValidationError('La date de fin doit être postérieure à la date de début')

    class Meta:
        ordered = True


class InsuranceCreateSchema(Schema):
    """
    Schéma simplifié pour la création d'assurance.
    """
    policy_number = fields.Str(required=True, validate=validate.Length(min=5, max=50))
    type = fields.Str(required=True, validate=validate.OneOf(InsuranceSchema.VALID_TYPES))
    amount = fields.Decimal(required=True, places=2, as_string=False, validate=validate.Range(min=0))
    start_date = fields.Date(required=True)
    end_date = fields.Date(required=True)
    status = fields.Str(validate=validate.OneOf(InsuranceSchema.VALID_STATUSES), load_default='active')
    client_id = fields.Int(required=True)
    branch_id = fields.Int(required=True)

    @validates('end_date')
    def validate_end_date(self, value):
        """Valide que la date de fin est postérieure à la date de début."""
        start_date = self.context.get('start_date')
        if start_date and value <= start_date:
            raise ValidationError('La date de fin doit être postérieure à la date de début')


class InsuranceUpdateSchema(Schema):
    """
    Schéma pour la mise à jour d'assurance.
    Tous les champs sont optionnels.
    """
    policy_number = fields.Str(validate=validate.Length(min=5, max=50))
    type = fields.Str(validate=validate.OneOf(InsuranceSchema.VALID_TYPES))
    amount = fields.Decimal(places=2, as_string=False, validate=validate.Range(min=0))
    start_date = fields.Date()
    end_date = fields.Date()
    status = fields.Str(validate=validate.OneOf(InsuranceSchema.VALID_STATUSES))
    client_id = fields.Int()
    branch_id = fields.Int()


class UserSchema(Schema):
    """
    Schéma de validation pour les utilisateurs.
    Attention : ne jamais exposer le password_hash !
    """
    VALID_ROLES = ['admin', 'manager', 'user']

    id = fields.Int(dump_only=True)
    username = fields.Str(
        required=True,
        validate=validate.Length(min=3, max=80),
        error_messages={'required': 'Le nom d\'utilisateur est obligatoire'}
    )
    email = fields.Email(
        required=True,
        validate=validate.Length(max=120),
        error_messages={'required': 'L\'email est obligatoire'}
    )
    role = fields.Str(
        validate=validate.OneOf(VALID_ROLES),
        load_default='user'
    )
    is_active = fields.Bool(load_default=True)
    branch_id = fields.Int(required=True)

    # Champs en lecture seule
    created_at = fields.DateTime(dump_only=True)
    updated_at = fields.DateTime(dump_only=True)

    # Nested schema pour la branche
    branch = fields.Nested(BranchSchema, dump_only=True)

    class Meta:
        ordered = True


class UserCreateSchema(Schema):
    """
    Schéma pour la création d'utilisateur.
    Inclut le mot de passe en clair (qui sera hashé avant stockage).
    """
    username = fields.Str(required=True, validate=validate.Length(min=3, max=80))
    email = fields.Email(required=True, validate=validate.Length(max=120))
    password = fields.Str(
        required=True,
        load_only=True,  # load_only = seulement en entrée, jamais en sortie
        validate=validate.Length(min=8),
        error_messages={
            'required': 'Le mot de passe est obligatoire',
            'validator_failed': 'Le mot de passe doit contenir au moins 8 caractères'
        }
    )
    role = fields.Str(validate=validate.OneOf(UserSchema.VALID_ROLES), load_default='user')
    branch_id = fields.Int(required=True)


class UserLoginSchema(Schema):
    """
    Schéma pour la connexion utilisateur.
    """
    username = fields.Str(required=True, error_messages={'required': 'Le nom d\'utilisateur est obligatoire'})
    password = fields.Str(
        required=True,
        load_only=True,
        error_messages={'required': 'Le mot de passe est obligatoire'}
    )


class AuditLogSchema(Schema):
    """
    Schéma de validation pour les logs d'audit.
    Lecture seule (les logs ne sont jamais modifiés).
    """
    VALID_ACTIONS = ['CREATE', 'UPDATE', 'DELETE', 'READ', 'LOGIN', 'LOGOUT']

    id = fields.Int(dump_only=True)
    user_id = fields.Int(dump_only=True)
    user = fields.Str(dump_only=True)  # Username de l'utilisateur
    action = fields.Str(dump_only=True, validate=validate.OneOf(VALID_ACTIONS))
    entity_type = fields.Str(dump_only=True)
    entity_id = fields.Int(dump_only=True, allow_none=True)
    details = fields.Str(dump_only=True, allow_none=True)
    timestamp = fields.DateTime(dump_only=True)

    class Meta:
        ordered = True


class PaginationSchema(Schema):
    """
    Schéma pour les métadonnées de pagination.
    Utilisé pour envelopper les résultats paginés.
    """
    page = fields.Int(required=True)
    per_page = fields.Int(required=True)
    total = fields.Int(required=True)
    pages = fields.Int(required=True)
    has_prev = fields.Bool(required=True)
    has_next = fields.Bool(required=True)


def create_paginated_schema(item_schema):
    """
    Fonction utilitaire pour créer un schéma de réponse paginée.

    Args:
        item_schema: Le schéma des items dans la liste

    Returns:
        Schema: Schéma de réponse paginée

    Exemple:
        PaginatedClientsSchema = create_paginated_schema(ClientSchema)
    """
    class PaginatedSchema(Schema):
        items = fields.List(fields.Nested(item_schema))
        pagination = fields.Nested(PaginationSchema)

        class Meta:
            ordered = True

    return PaginatedSchema


# Instances de schémas réutilisables
branch_schema = BranchSchema()
branches_schema = BranchSchema(many=True)

client_schema = ClientSchema()
clients_schema = ClientSchema(many=True)
client_create_schema = ClientCreateSchema()
client_update_schema = ClientUpdateSchema()

insurance_schema = InsuranceSchema()
insurances_schema = InsuranceSchema(many=True)
insurance_create_schema = InsuranceCreateSchema()
insurance_update_schema = InsuranceUpdateSchema()

user_schema = UserSchema()
users_schema = UserSchema(many=True)
user_create_schema = UserCreateSchema()
user_login_schema = UserLoginSchema()

audit_log_schema = AuditLogSchema()
audit_logs_schema = AuditLogSchema(many=True)
