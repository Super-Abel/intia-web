from functools import wraps
from flask import jsonify
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity
from app.models import User


def jwt_required_custom(fn):
    """
    Décorateur personnalisé pour vérifier le JWT.
    Vérifie également que l'utilisateur est actif.

    Usage:
        @jwt_required_custom
        def protected_route():
            ...
    """
    @wraps(fn)
    def wrapper(*args, **kwargs):
        # Vérifier la présence et validité du JWT
        verify_jwt_in_request()

        # Récupérer l'identité de l'utilisateur depuis le token
        current_user = get_jwt_identity()

        # Vérifier que l'utilisateur existe et est actif
        user = User.query.get(current_user['id'])
        if not user or not user.is_active:
            return jsonify({'error': True, 'message': 'User account is inactive or not found'}), 403

        return fn(*args, **kwargs)

    return wrapper


def role_required(*allowed_roles):
    """
    Décorateur pour restreindre l'accès selon le rôle utilisateur.
    Combine la vérification JWT et la vérification de rôle.

    Args:
        *allowed_roles: Liste des rôles autorisés ('admin', 'manager', 'user')

    Usage:
        @role_required('admin', 'manager')
        def admin_only_route():
            ...
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            # Vérifier le JWT
            verify_jwt_in_request()

            # Récupérer l'identité
            current_user = get_jwt_identity()

            # Vérifier que l'utilisateur existe
            user = User.query.get(current_user['id'])
            if not user or not user.is_active:
                return jsonify({'error': True, 'message': 'User account is inactive or not found'}), 403

            # Vérifier le rôle
            if user.role not in allowed_roles:
                return jsonify({
                    'error': True,
                    'message': f'Access denied. Required role: {", ".join(allowed_roles)}'
                }), 403

            return fn(*args, **kwargs)

        return wrapper
    return decorator


def validate_json(*required_fields):
    """
    Décorateur pour valider la présence de champs requis dans le JSON.

    Args:
        *required_fields: Liste des champs obligatoires

    Usage:
        @validate_json('email', 'password')
        def login():
            ...
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            from flask import request

            # Vérifier que la requête contient du JSON
            if not request.is_json:
                return jsonify({
                    'error': True,
                    'message': 'Content-Type must be application/json'
                }), 400

            data = request.get_json()

            # Vérifier la présence des champs requis
            missing_fields = [field for field in required_fields if field not in data]

            if missing_fields:
                return jsonify({
                    'error': True,
                    'message': f'Missing required fields: {", ".join(missing_fields)}'
                }), 400

            return fn(*args, **kwargs)

        return wrapper
    return decorator


def handle_errors(fn):
    """
    Décorateur pour gérer automatiquement les erreurs courantes.
    Convertit les exceptions en réponses JSON appropriées.

    Usage:
        @handle_errors
        def my_route():
            ...
    """
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)

        except ValueError as e:
            # Erreurs de validation métier
            return jsonify({
                'error': True,
                'message': str(e),
                'code': 'VALIDATION_ERROR'
            }), 400

        except KeyError as e:
            # Champ manquant
            return jsonify({
                'error': True,
                'message': f'Missing field: {str(e)}',
                'code': 'MISSING_FIELD'
            }), 400

        except Exception as e:
            # Autres erreurs inattendues
            import traceback
            traceback.print_exc()

            return jsonify({
                'error': True,
                'message': 'An unexpected error occurred',
                'code': 'INTERNAL_ERROR'
            }), 500

    return wrapper


def paginate(default_per_page=20, max_per_page=100):
    """
    Décorateur pour extraire automatiquement les paramètres de pagination.
    Ajoute les paramètres 'page' et 'per_page' aux kwargs de la fonction.

    Args:
        default_per_page (int): Nombre d'éléments par page par défaut
        max_per_page (int): Nombre maximum d'éléments par page

    Usage:
        @paginate(default_per_page=20, max_per_page=100)
        def list_items(page, per_page):
            ...
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            from flask import request

            # Extraire les paramètres de pagination
            page = request.args.get('page', 1, type=int)
            per_page = request.args.get('per_page', default_per_page, type=int)

            # Limiter per_page au maximum autorisé
            per_page = min(per_page, max_per_page)

            # Assurer des valeurs positives
            page = max(1, page)
            per_page = max(1, per_page)

            # Ajouter aux kwargs
            kwargs['page'] = page
            kwargs['per_page'] = per_page

            return fn(*args, **kwargs)

        return wrapper
    return decorator


def log_route(fn):
    """
    Décorateur pour logger automatiquement les appels aux routes.

    Usage:
        @log_route
        def my_route():
            ...
    """
    @wraps(fn)
    def wrapper(*args, **kwargs):
        from flask import request, current_app

        current_app.logger.info(
            f"Route called: {request.method} {request.path} - "
            f"IP: {request.remote_addr}"
        )

        return fn(*args, **kwargs)

    return wrapper
