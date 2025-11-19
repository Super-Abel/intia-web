from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate

from app.config import get_config
from app.models import db
from app.utils.logging_config import setup_logging


def create_app(config_name=None):
    """
    Factory Pattern pour créer et configurer l'application Flask.

    Le factory pattern offre plusieurs avantages :
    - Facilite les tests (création d'instances de test)
    - Permet différentes configurations (dev, test, prod)
    - Évite les imports circulaires
    - Centralise l'initialisation

    Args:
        config_name (str): Nom de la configuration ('development', 'testing', 'production')

    Returns:
        Flask: Instance de l'application Flask configurée
    """
    # Créer l'instance Flask
    app = Flask(__name__)

    # Charger la configuration
    config = get_config(config_name)
    app.config.from_object(config)

    # Initialiser les extensions
    initialize_extensions(app)

    # Enregistrer les blueprints (routes)
    register_blueprints(app)

    # Configurer les gestionnaires d'erreurs
    register_error_handlers(app)

    # Configurer le logging
    setup_logging(app)

    # Hook pour initialiser la base de données
    with app.app_context():
        initialize_database(app)

    app.logger.info(f"Application initialized with config: {config_name or 'default'}")

    return app


def initialize_extensions(app):
    """
    Initialise toutes les extensions Flask.

    Args:
        app: Instance Flask
    """
    # SQLAlchemy pour l'ORM
    db.init_app(app)

    # Flask-Migrate pour les migrations de base de données
    Migrate(app, db)

    # JWT pour l'authentification
    jwt = JWTManager(app)

    # Configuration des callbacks JWT personnalisés
    configure_jwt_callbacks(jwt)

    # CORS pour permettre les requêtes depuis le frontend
    CORS(app, origins=app.config.get('CORS_ORIGINS', '*'))


def configure_jwt_callbacks(jwt):
    """
    Configure les callbacks personnalisés pour JWT.

    Args:
        jwt: Instance JWTManager
    """
    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        """Callback quand le token a expiré."""
        return jsonify({
            'error': True,
            'message': 'Token has expired',
            'code': 'TOKEN_EXPIRED'
        }), 401

    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        """Callback quand le token est invalide."""
        return jsonify({
            'error': True,
            'message': 'Invalid token',
            'code': 'INVALID_TOKEN'
        }), 401

    @jwt.unauthorized_loader
    def missing_token_callback(error):
        """Callback quand le token est manquant."""
        return jsonify({
            'error': True,
            'message': 'Authorization token is missing',
            'code': 'MISSING_TOKEN'
        }), 401

    @jwt.revoked_token_loader
    def revoked_token_callback(jwt_header, jwt_payload):
        """Callback quand le token a été révoqué."""
        return jsonify({
            'error': True,
            'message': 'Token has been revoked',
            'code': 'TOKEN_REVOKED'
        }), 401


def register_blueprints(app):
    """
    Enregistre tous les blueprints (routes) de l'application.

    Args:
        app: Instance Flask
    """
    from app.routes.auth import auth_bp
    from app.routes.clients import clients_bp
    from app.routes.insurances import insurances_bp
    from app.routes.branches import branches_bp

    # Enregistrer les blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(clients_bp)
    app.register_blueprint(insurances_bp)
    app.register_blueprint(branches_bp)

    # Route de santé pour le monitoring
    @app.route('/health', methods=['GET'])
    def health_check():
        """
        Endpoint de santé pour vérifier que l'API est opérationnelle.
        Utilisé par les outils de monitoring.
        """
        try:
            # Vérifier la connexion à la base de données
            db.session.execute(db.text('SELECT 1'))

            return jsonify({
                'status': 'healthy',
                'database': 'connected',
                'version': '1.0.0'
            }), 200
        except Exception as e:
            return jsonify({
                'status': 'unhealthy',
                'database': 'disconnected',
                'error': str(e)
            }), 503

    # Route racine
    @app.route('/', methods=['GET'])
    def index():
        """Route racine de l'API."""
        return jsonify({
            'message': 'INTIA Assurance API',
            'version': '1.0.0',
            'endpoints': {
                'auth': '/api/auth',
                'clients': '/api/clients',
                'insurances': '/api/insurances',
                'branches': '/api/branches',
                'health': '/health'
            }
        }), 200


def register_error_handlers(app):
    """
    Enregistre les gestionnaires d'erreurs globaux.

    Args:
        app: Instance Flask
    """
    @app.errorhandler(404)
    def not_found(error):
        """Gestionnaire pour erreur 404."""
        return jsonify({
            'error': True,
            'message': 'Resource not found',
            'code': 'NOT_FOUND'
        }), 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        """Gestionnaire pour erreur 405."""
        return jsonify({
            'error': True,
            'message': 'Method not allowed',
            'code': 'METHOD_NOT_ALLOWED'
        }), 405

    @app.errorhandler(500)
    def internal_error(error):
        """Gestionnaire pour erreur 500."""
        app.logger.error(f'Internal Server Error: {str(error)}')

        return jsonify({
            'error': True,
            'message': 'Internal server error',
            'code': 'INTERNAL_ERROR'
        }), 500

    @app.errorhandler(Exception)
    def handle_exception(error):
        """Gestionnaire pour toutes les exceptions non gérées."""
        app.logger.error(f'Unhandled Exception: {str(error)}', exc_info=True)

        return jsonify({
            'error': True,
            'message': 'An unexpected error occurred',
            'code': 'UNEXPECTED_ERROR'
        }), 500


def initialize_database(app):
    """
    Initialise la base de données avec des données de base si nécessaire.

    Args:
        app: Instance Flask
    """
    from app.models import Branch, User

    # Créer toutes les tables si elles n'existent pas
    db.create_all()

    # Vérifier si les branches existent déjà
    if Branch.query.count() == 0:
        # Créer les 3 branches INTIA
        branches = [
            Branch(name='Direction Générale', code='DG'),
            Branch(name='INTIA-Douala', code='DOUALA'),
            Branch(name='INTIA-Yaoundé', code='YAOUNDE')
        ]

        for branch in branches:
            db.session.add(branch)

        db.session.commit()
        app.logger.info('Branches initialized successfully')

    # Créer un utilisateur admin par défaut si aucun utilisateur n'existe
    if User.query.count() == 0:
        # Récupérer la première branche (Direction Générale)
        dg_branch = Branch.query.filter_by(code='DG').first()

        if dg_branch:
            admin_user = User(
                username='admin',
                email='admin@intia.com',
                branch_id=dg_branch.id,
                role=User.ROLE_ADMIN,
                is_active=True
            )
            admin_user.set_password('admin123')  # Mot de passe par défaut (à changer)

            db.session.add(admin_user)
            db.session.commit()

            app.logger.info('Default admin user created - Username: admin, Password: admin123')
