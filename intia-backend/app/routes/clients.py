from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from marshmallow import ValidationError

from app.services.client_service import ClientService
from app.schemas import client_schema, clients_schema, client_create_schema, client_update_schema
from app.utils.decorators import handle_errors, paginate

# Blueprint pour la gestion des clients
clients_bp = Blueprint('clients', __name__, url_prefix='/api/clients')

# Instance du service client
client_service = ClientService()


@clients_bp.route('', methods=['GET'])
@jwt_required()
@paginate(default_per_page=20, max_per_page=100)
@handle_errors
def list_clients(page, per_page):
    """
    Liste tous les clients avec pagination.

    Query Parameters:
        - page (int): Numéro de page (défaut: 1)
        - per_page (int): Éléments par page (défaut: 20, max: 100)
        - branch_id (int, optional): Filtrer par branche
        - search (str, optional): Recherche textuelle

    Headers:
        Authorization: Bearer <access_token>

    Returns:
        200: Liste paginée des clients
    """
    branch_id = request.args.get('branch_id', type=int)
    search = request.args.get('search', type=str)

    # Recherche textuelle ou liste normale
    if search:
        pagination = client_service.search_clients(search, page, per_page)
    else:
        pagination = client_service.get_all_clients(page, per_page, branch_id)

    return jsonify({
        'error': False,
        'data': {
            'items': clients_schema.dump(pagination.items),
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


@clients_bp.route('/<int:client_id>', methods=['GET'])
@jwt_required()
@handle_errors
def get_client(client_id):
    """
    Récupère les détails d'un client.

    Args:
        client_id (int): ID du client

    Query Parameters:
        - with_insurances (bool): Inclure les assurances du client

    Headers:
        Authorization: Bearer <access_token>

    Returns:
        200: Détails du client
        404: Client non trouvé
    """
    with_insurances = request.args.get('with_insurances', 'false').lower() == 'true'

    if with_insurances:
        result = client_service.get_client_with_insurances(client_id)
        client_data = client_schema.dump(result['client'])
        client_data['insurances'] = [ins.to_dict(include_client=False) for ins in result['insurances']]
        data = client_data
    else:
        client = client_service.get_client_by_id(client_id)
        data = client_schema.dump(client)

    return jsonify({
        'error': False,
        'data': data
    }), 200


@clients_bp.route('', methods=['POST'])
@jwt_required()
@handle_errors
def create_client():
    """
    Crée un nouveau client.

    Request Body (JSON):
        {
            "first_name": "string",
            "last_name": "string",
            "email": "string",
            "phone": "string" (optional),
            "address": "string" (optional),
            "branch_id": int
        }

    Headers:
        Authorization: Bearer <access_token>

    Returns:
        201: Client créé avec succès
        400: Données invalides
    """
    data = request.get_json()
    current_user = get_jwt_identity()

    # Valider avec Marshmallow
    try:
        validated_data = client_create_schema.load(data)
    except ValidationError as err:
        return jsonify({'error': True, 'message': 'Validation failed', 'details': err.messages}), 400

    # Créer le client
    client = client_service.create_client(validated_data, user_id=current_user['id'])

    return jsonify({
        'error': False,
        'message': 'Client created successfully',
        'data': client_schema.dump(client)
    }), 201


@clients_bp.route('/<int:client_id>', methods=['PUT'])
@jwt_required()
@handle_errors
def update_client(client_id):
    """
    Met à jour un client existant.

    Args:
        client_id (int): ID du client

    Request Body (JSON):
        {
            "first_name": "string" (optional),
            "last_name": "string" (optional),
            "email": "string" (optional),
            "phone": "string" (optional),
            "address": "string" (optional),
            "branch_id": int (optional)
        }

    Headers:
        Authorization: Bearer <access_token>

    Returns:
        200: Client mis à jour
        400: Données invalides
        404: Client non trouvé
    """
    data = request.get_json()
    current_user = get_jwt_identity()

    # Valider avec Marshmallow
    try:
        validated_data = client_update_schema.load(data)
    except ValidationError as err:
        return jsonify({'error': True, 'message': 'Validation failed', 'details': err.messages}), 400

    # Mettre à jour le client
    client = client_service.update_client(client_id, validated_data, user_id=current_user['id'])

    return jsonify({
        'error': False,
        'message': 'Client updated successfully',
        'data': client_schema.dump(client)
    }), 200


@clients_bp.route('/<int:client_id>', methods=['DELETE'])
@jwt_required()
@handle_errors
def delete_client(client_id):
    """
    Supprime un client.

    Args:
        client_id (int): ID du client

    Headers:
        Authorization: Bearer <access_token>

    Returns:
        204: Client supprimé
        400: Client a des assurances liées
        404: Client non trouvé
    """
    current_user = get_jwt_identity()

    # Supprimer le client
    client_service.delete_client(client_id, user_id=current_user['id'])

    return '', 204


@clients_bp.route('/stats', methods=['GET'])
@jwt_required()
@handle_errors
def get_stats():
    """
    Récupère des statistiques sur les clients.

    Query Parameters:
        - branch_id (int, optional): Filtrer par branche

    Headers:
        Authorization: Bearer <access_token>

    Returns:
        200: Statistiques
    """
    branch_id = request.args.get('branch_id', type=int)

    total_clients = client_service.count_clients(branch_id)
    recent_clients = client_service.get_recent_clients(limit=5)

    return jsonify({
        'error': False,
        'data': {
            'total_clients': total_clients,
            'recent_clients': clients_schema.dump(recent_clients)
        }
    }), 200
