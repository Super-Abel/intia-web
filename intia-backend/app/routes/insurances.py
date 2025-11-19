from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from marshmallow import ValidationError

from app.services.insurance_service import InsuranceService
from app.schemas import insurance_schema, insurances_schema, insurance_create_schema, insurance_update_schema
from app.utils.decorators import handle_errors, paginate

# Blueprint pour la gestion des assurances
insurances_bp = Blueprint('insurances', __name__, url_prefix='/api/insurances')

# Instance du service
insurance_service = InsuranceService()


@insurances_bp.route('', methods=['GET'])
@jwt_required()
@paginate(default_per_page=20, max_per_page=100)
@handle_errors
def list_insurances(page, per_page):
    """
    Liste toutes les assurances avec pagination et filtres.

    Query Parameters:
        - page (int): Numéro de page
        - per_page (int): Éléments par page
        - type (str): Filtrer par type
        - status (str): Filtrer par statut
        - branch_id (int): Filtrer par branche
        - client_id (int): Filtrer par client

    Returns:
        200: Liste paginée des assurances
    """
    # Construire les filtres depuis query params
    filters = {}
    if request.args.get('type'):
        filters['type'] = request.args.get('type')
    if request.args.get('status'):
        filters['status'] = request.args.get('status')
    if request.args.get('branch_id'):
        filters['branch_id'] = request.args.get('branch_id', type=int)
    if request.args.get('client_id'):
        filters['client_id'] = request.args.get('client_id', type=int)

    pagination = insurance_service.get_all_insurances(page, per_page, filters if filters else None)

    return jsonify({
        'error': False,
        'data': {
            'items': insurances_schema.dump(pagination.items),
            'pagination': {
                'page': pagination.page,
                'per_page': pagination.per_page,
                'total': pagination.total,
                'pages': pagination.pages,
                'has_prev': pagination.has_prev,
                'has_next': pagination.has_next
            }
        }
    }), 200


@insurances_bp.route('/<int:insurance_id>', methods=['GET'])
@jwt_required()
@handle_errors
def get_insurance(insurance_id):
    """
    Récupère les détails d'une assurance.

    Args:
        insurance_id (int): ID de l'assurance

    Returns:
        200: Détails de l'assurance
        404: Assurance non trouvée
    """
    insurance = insurance_service.get_insurance_by_id(insurance_id)

    return jsonify({
        'error': False,
        'data': insurance_schema.dump(insurance)
    }), 200


@insurances_bp.route('/client/<int:client_id>', methods=['GET'])
@jwt_required()
@paginate(default_per_page=20, max_per_page=100)
@handle_errors
def get_client_insurances(client_id, page, per_page):
    """
    Récupère toutes les assurances d'un client.

    Args:
        client_id (int): ID du client

    Returns:
        200: Liste paginée des assurances du client
        404: Client non trouvé
    """
    pagination = insurance_service.get_insurances_by_client(client_id, page, per_page)

    return jsonify({
        'error': False,
        'data': {
            'items': insurances_schema.dump(pagination.items),
            'pagination': {
                'page': pagination.page,
                'per_page': pagination.per_page,
                'total': pagination.total,
                'pages': pagination.pages,
                'has_prev': pagination.has_prev,
                'has_next': pagination.has_next
            }
        }
    }), 200


@insurances_bp.route('', methods=['POST'])
@jwt_required()
@handle_errors
def create_insurance():
    """
    Crée une nouvelle assurance.

    Request Body (JSON):
        {
            "policy_number": "string",
            "type": "string",
            "amount": float,
            "start_date": "YYYY-MM-DD",
            "end_date": "YYYY-MM-DD",
            "status": "string" (optional),
            "client_id": int,
            "branch_id": int
        }

    Returns:
        201: Assurance créée
        400: Données invalides
    """
    data = request.get_json()
    current_user = get_jwt_identity()

    # Ajouter start_date au contexte pour validation de end_date
    context = {'start_date': data.get('start_date')}

    try:
        validated_data = insurance_create_schema.load(data, context=context)
    except ValidationError as err:
        return jsonify({'error': True, 'message': 'Validation failed', 'details': err.messages}), 400

    insurance = insurance_service.create_insurance(validated_data, user_id=current_user['id'])

    return jsonify({
        'error': False,
        'message': 'Insurance created successfully',
        'data': insurance_schema.dump(insurance)
    }), 201


@insurances_bp.route('/<int:insurance_id>', methods=['PUT'])
@jwt_required()
@handle_errors
def update_insurance(insurance_id):
    """
    Met à jour une assurance.

    Args:
        insurance_id (int): ID de l'assurance

    Request Body (JSON): Champs à mettre à jour

    Returns:
        200: Assurance mise à jour
        400: Données invalides
        404: Assurance non trouvée
    """
    data = request.get_json()
    current_user = get_jwt_identity()

    try:
        validated_data = insurance_update_schema.load(data)
    except ValidationError as err:
        return jsonify({'error': True, 'message': 'Validation failed', 'details': err.messages}), 400

    insurance = insurance_service.update_insurance(insurance_id, validated_data, user_id=current_user['id'])

    return jsonify({
        'error': False,
        'message': 'Insurance updated successfully',
        'data': insurance_schema.dump(insurance)
    }), 200


@insurances_bp.route('/<int:insurance_id>', methods=['DELETE'])
@jwt_required()
@handle_errors
def delete_insurance(insurance_id):
    """
    Supprime une assurance.

    Args:
        insurance_id (int): ID de l'assurance

    Returns:
        204: Assurance supprimée
        404: Assurance non trouvée
    """
    current_user = get_jwt_identity()

    insurance_service.delete_insurance(insurance_id, user_id=current_user['id'])

    return '', 204


@insurances_bp.route('/expiring-soon', methods=['GET'])
@jwt_required()
@paginate(default_per_page=20, max_per_page=100)
@handle_errors
def get_expiring_soon(page, per_page):
    """
    Récupère les assurances qui expirent bientôt.

    Query Parameters:
        - days (int): Nombre de jours (défaut: 30)

    Returns:
        200: Liste des assurances expirant bientôt
    """
    days = request.args.get('days', 30, type=int)

    pagination = insurance_service.get_expiring_soon(days, page, per_page)

    return jsonify({
        'error': False,
        'data': {
            'items': insurances_schema.dump(pagination.items),
            'pagination': {
                'page': pagination.page,
                'per_page': pagination.per_page,
                'total': pagination.total,
                'pages': pagination.pages,
                'has_prev': pagination.has_prev,
                'has_next': pagination.has_next
            }
        }
    }), 200


@insurances_bp.route('/stats', methods=['GET'])
@jwt_required()
@handle_errors
def get_stats():
    """
    Récupère des statistiques sur les assurances.

    Query Parameters:
        - branch_id (int, optional): Filtrer par branche

    Returns:
        200: Statistiques
    """
    branch_id = request.args.get('branch_id', type=int)

    stats = insurance_service.get_statistics(branch_id)

    return jsonify({
        'error': False,
        'data': stats
    }), 200
