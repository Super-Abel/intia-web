import os
from app import create_app

# Déterminer l'environnement depuis la variable FLASK_ENV
# Par défaut, utiliser 'development'
config_name = os.environ.get('FLASK_ENV', 'development')

# Créer l'application via le factory pattern
app = create_app(config_name)

if __name__ == '__main__':
    # En mode développement, Flask lance son serveur intégré
    # En production, utiliser Gunicorn: gunicorn -w 4 -b 0.0.0.0:5000 run:app

    # Récupérer le port depuis les variables d'environnement ou utiliser 5000
    port = int(os.environ.get('PORT', 5000))

    # Récupérer l'hôte (0.0.0.0 pour écouter sur toutes les interfaces)
    host = os.environ.get('HOST', '0.0.0.0')

    # Lancer l'application
    # debug=True active le rechargement automatique et le debugger
    # En production, debug doit TOUJOURS être False
    app.run(
        host=host,
        port=port,
        debug=app.config.get('DEBUG', False)
    )
