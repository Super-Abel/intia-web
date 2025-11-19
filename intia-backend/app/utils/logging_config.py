import logging
import os
from logging.handlers import RotatingFileHandler
from datetime import datetime


def setup_logging(app):
    """
    Configure le système de logging pour l'application.

    Met en place :
    - Log rotation (fichiers limités en taille)
    - Formatage structuré des logs
    - Niveaux de log différents selon l'environnement
    - Logs dans fichier ET console

    Args:
        app: Instance Flask
    """
    # Créer le dossier de logs s'il n'existe pas
    log_dir = app.config.get('LOG_DIR', 'logs')
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)

    # Niveau de log selon la configuration
    log_level_str = app.config.get('LOG_LEVEL', 'INFO')
    log_level = getattr(logging, log_level_str.upper(), logging.INFO)

    # Format des logs : timestamp, niveau, module, message
    log_format = logging.Formatter(
        '[%(asctime)s] %(levelname)s in %(module)s: %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Handler pour fichier avec rotation
    # Rotation quand le fichier atteint 10MB, garde 10 backups
    log_file = app.config.get('LOG_FILE', os.path.join(log_dir, 'intia.log'))
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=10
    )
    file_handler.setFormatter(log_format)
    file_handler.setLevel(log_level)

    # Handler pour console (affichage terminal)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(log_format)
    console_handler.setLevel(log_level)

    # Configurer le logger de l'application Flask
    app.logger.addHandler(file_handler)
    app.logger.addHandler(console_handler)
    app.logger.setLevel(log_level)

    # Désactiver les logs trop verbeux de Werkzeug en production
    if not app.debug:
        werkzeug_logger = logging.getLogger('werkzeug')
        werkzeug_logger.setLevel(logging.WARNING)

    app.logger.info(f'Logging configured - Level: {log_level_str}, File: {log_file}')


def log_request(app, request, response=None, error=None):
    """
    Log une requête HTTP avec ses détails.

    Args:
        app: Instance Flask
        request: Objet Request Flask
        response: Objet Response Flask (optionnel)
        error: Exception en cas d'erreur (optionnel)
    """
    # Informations de base sur la requête
    log_data = {
        'method': request.method,
        'path': request.path,
        'ip': request.remote_addr,
        'user_agent': request.user_agent.string if request.user_agent else 'Unknown'
    }

    # Ajouter le statut de la réponse si disponible
    if response:
        log_data['status'] = response.status_code

    # Log différent selon le résultat
    if error:
        app.logger.error(
            f"{log_data['method']} {log_data['path']} - "
            f"IP: {log_data['ip']} - "
            f"Error: {str(error)}"
        )
    elif response and response.status_code >= 400:
        app.logger.warning(
            f"{log_data['method']} {log_data['path']} - "
            f"Status: {log_data['status']} - "
            f"IP: {log_data['ip']}"
        )
    else:
        app.logger.info(
            f"{log_data['method']} {log_data['path']} - "
            f"Status: {log_data.get('status', 'N/A')} - "
            f"IP: {log_data['ip']}"
        )


def log_database_operation(app, operation, model, entity_id=None, user_id=None):
    """
    Log une opération sur la base de données.

    Args:
        app: Instance Flask
        operation (str): Type d'opération (CREATE, UPDATE, DELETE)
        model (str): Nom du modèle concerné
        entity_id (int, optional): ID de l'entité
        user_id (int, optional): ID de l'utilisateur
    """
    app.logger.info(
        f"DB Operation: {operation} on {model}"
        f"{f'#{entity_id}' if entity_id else ''}"
        f"{f' by User#{user_id}' if user_id else ''}"
    )


def log_error(app, error, context=None):
    """
    Log une erreur avec contexte.

    Args:
        app: Instance Flask
        error: Exception
        context (dict, optional): Contexte additionnel
    """
    error_msg = f"Error: {type(error).__name__} - {str(error)}"

    if context:
        error_msg += f" | Context: {context}"

    app.logger.error(error_msg, exc_info=True)  # exc_info=True pour stack trace
