from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required

from app.models import Branch
from app.schemas import branch_schema, branches_schema
from app.utils.decorators import handle_errors

# Blueprint pour les branches (lecture seule)
branches_bp = Blueprint('branches', __name__, url_prefix='/api/branches')


@branches_bp.route('', methods=['GET'])
@jwt_required()
@handle_errors
def list_branches():
    """
    Liste toutes les branches/entités INTIA.

    Les branches sont en lecture seule (données de référence).

    Headers:
        Authorization: Bearer <access_token>

    Returns:
        200: Liste des branches
    """
    branches = Branch.query.all()

    return jsonify({
        'error': False,
        'data': branches_schema.dump(branches)
    }), 200


@branches_bp.route('/<int:branch_id>', methods=['GET'])
@jwt_required()
@handle_errors
def get_branch(branch_id):
    """
    Récupère les détails d'une branche.

    Args:
        branch_id (int): ID de la branche

    Headers:
        Authorization: Bearer <access_token>

    Returns:
        200: Détails de la branche
        404: Branche non trouvée
    """
    branch = Branch.query.get(branch_id)

    if not branch:
        return jsonify({
            'error': True,
            'message': f'Branch with ID {branch_id} not found'
        }), 404

    return jsonify({
        'error': False,
        'data': branch_schema.dump(branch)
    }), 200


@branches_bp.route('/<int:branch_id>/stats', methods=['GET'])
@jwt_required()
@handle_errors
def get_branch_stats(branch_id):
    """
    Récupère des statistiques pour une branche.

    Args:
        branch_id (int): ID de la branche

    Returns:
        200: Statistiques de la branche
        404: Branche non trouvée
    """
    branch = Branch.query.get(branch_id)

    if not branch:
        return jsonify({
            'error': True,
            'message': f'Branch with ID {branch_id} not found'
        }), 404

    # Compter les clients et assurances de cette branche
    clients_count = branch.clients.count()
    insurances_count = branch.insurances.count()
    users_count = branch.users.count()

    return jsonify({
        'error': False,
        'data': {
            'branch': branch_schema.dump(branch),
            'stats': {
                'total_clients': clients_count,
                'total_insurances': insurances_count,
                'total_users': users_count
            }
        }
    }), 200
