from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, create_access_token
from marshmallow import ValidationError

from app.services.auth_service import AuthService
from app.schemas import user_create_schema, user_login_schema, user_schema
from app.utils.decorators import handle_errors, validate_json, role_required

# Créer le blueprint pour l'authentification
# Tous les endpoints de ce blueprint seront préfixés par /api/auth
auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')


@auth_bp.route('/register', methods=['POST'])
@handle_errors
def register():
    """
    Endpoint pour l'inscription d'un nouvel utilisateur.

    Request Body (JSON):
        {
            "username": "string",
            "email": "string",
            "password": "string",
            "branch_id": int,
            "role": "string" (optional, default: "user")
        }

    Returns:
        201: Utilisateur créé avec succès
        400: Données invalides
    """
    data = request.get_json()

    # Valider les données avec Marshmallow
    try:
        validated_data = user_create_schema.load(data)
    except ValidationError as err:
        return jsonify({'error': True, 'message': 'Validation failed', 'details': err.messages}), 400

    # Créer l'utilisateur via le service
    user = AuthService.register_user(validated_data)

    return jsonify({
        'error': False,
        'message': 'User registered successfully',
        'user': user_schema.dump(user)
    }), 201


@auth_bp.route('/login', methods=['POST'])
@handle_errors
def login():
    """
    Endpoint pour la connexion utilisateur.

    Request Body (JSON):
        {
            "username": "string",
            "password": "string"
        }

    Returns:
        200: Connexion réussie avec tokens JWT
        400: Données invalides
        401: Authentification échouée
    """
    data = request.get_json()

    # Valider les données
    try:
        validated_data = user_login_schema.load(data)
    except ValidationError as err:
        return jsonify({'error': True, 'message': 'Validation failed', 'details': err.messages}), 400

    # Authentifier et générer les tokens
    try:
        tokens_data = AuthService.login(
            username=validated_data['username'],
            password=validated_data['password']
        )

        return jsonify({
            'error': False,
            'message': 'Login successful',
            'data': tokens_data
        }), 200

    except ValueError as e:
        return jsonify({'error': True, 'message': str(e)}), 401


@auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
@handle_errors
def refresh():
    """
    Endpoint pour rafraîchir le token d'accès.
    Nécessite un refresh token valide.

    Headers:
        Authorization: Bearer <refresh_token>

    Returns:
        200: Nouveau access token
        401: Refresh token invalide
    """
    # Récupérer l'identité depuis le refresh token
    current_user = get_jwt_identity()

    # Générer un nouveau access token
    new_access_token = create_access_token(identity=current_user)

    return jsonify({
        'error': False,
        'message': 'Token refreshed successfully',
        'access_token': new_access_token
    }), 200


@auth_bp.route('/me', methods=['GET'])
@jwt_required()
@handle_errors
def get_current_user():
    """
    Endpoint pour récupérer les informations de l'utilisateur connecté.

    Headers:
        Authorization: Bearer <access_token>

    Returns:
        200: Informations utilisateur
        401: Non authentifié
    """
    # Récupérer l'identité depuis le token
    current_user_identity = get_jwt_identity()

    # Récupérer l'utilisateur complet depuis la base de données
    user = AuthService.get_user_by_id(current_user_identity['id'])

    return jsonify({
        'error': False,
        'user': user_schema.dump(user)
    }), 200


@auth_bp.route('/change-password', methods=['POST'])
@jwt_required()
@handle_errors
@validate_json('old_password', 'new_password')
def change_password():
    """
    Endpoint pour changer le mot de passe de l'utilisateur connecté.

    Request Body (JSON):
        {
            "old_password": "string",
            "new_password": "string"
        }

    Headers:
        Authorization: Bearer <access_token>

    Returns:
        200: Mot de passe changé avec succès
        400: Données invalides
        401: Ancien mot de passe incorrect
    """
    data = request.get_json()
    current_user_identity = get_jwt_identity()

    # Changer le mot de passe
    AuthService.change_password(
        user_id=current_user_identity['id'],
        old_password=data['old_password'],
        new_password=data['new_password']
    )

    return jsonify({
        'error': False,
        'message': 'Password changed successfully'
    }), 200


@auth_bp.route('/users', methods=['GET'])
@jwt_required()
@role_required('admin')
@handle_errors
def list_users():
    """
    Endpoint pour lister tous les utilisateurs (admin uniquement).

    Headers:
        Authorization: Bearer <access_token>

    Returns:
        200: Liste des utilisateurs
        403: Accès refusé (non admin)
    """
    from app.models import User

    users = User.query.all()

    return jsonify({
        'error': False,
        'users': user_schema.dump(users, many=True)
    }), 200


@auth_bp.route('/users/<int:user_id>', methods=['GET'])
@jwt_required()
@role_required('admin', 'manager')
@handle_errors
def get_user(user_id):
    """
    Endpoint pour récupérer un utilisateur spécifique (admin/manager).

    Args:
        user_id (int): ID de l'utilisateur

    Headers:
        Authorization: Bearer <access_token>

    Returns:
        200: Informations utilisateur
        403: Accès refusé
        404: Utilisateur non trouvé
    """
    user = AuthService.get_user_by_id(user_id)

    return jsonify({
        'error': False,
        'user': user_schema.dump(user)
    }), 200


@auth_bp.route('/users/<int:user_id>/deactivate', methods=['POST'])
@jwt_required()
@role_required('admin')
@handle_errors
def deactivate_user(user_id):
    """
    Endpoint pour désactiver un utilisateur (admin uniquement).

    Args:
        user_id (int): ID de l'utilisateur à désactiver

    Headers:
        Authorization: Bearer <access_token>

    Returns:
        200: Utilisateur désactivé
        403: Accès refusé
    """
    current_user_identity = get_jwt_identity()

    user = AuthService.deactivate_user(user_id, current_user_identity['id'])

    return jsonify({
        'error': False,
        'message': 'User deactivated successfully',
        'user': user_schema.dump(user)
    }), 200


@auth_bp.route('/users/<int:user_id>/activate', methods=['POST'])
@jwt_required()
@role_required('admin')
@handle_errors
def activate_user(user_id):
    """
    Endpoint pour activer un utilisateur (admin uniquement).

    Args:
        user_id (int): ID de l'utilisateur à activer

    Headers:
        Authorization: Bearer <access_token>

    Returns:
        200: Utilisateur activé
        403: Accès refusé
    """
    current_user_identity = get_jwt_identity()

    user = AuthService.activate_user(user_id, current_user_identity['id'])

    return jsonify({
        'error': False,
        'message': 'User activated successfully',
        'user': user_schema.dump(user)
    }), 200
