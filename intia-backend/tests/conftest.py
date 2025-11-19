import pytest
from app import create_app
from app.models import db, Branch, User


@pytest.fixture
def app():
    """
    Fixture qui crée une instance de l'application en mode test.
    Utilise une base de données en mémoire pour des tests rapides.
    """
    # Créer l'application avec la configuration de test
    app = create_app('testing')

    # Contexte d'application pour les opérations de base de données
    with app.app_context():
        # Créer toutes les tables
        db.create_all()

        # Créer les données de test de base
        setup_test_data()

        yield app

        # Nettoyer après les tests
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """
    Fixture qui fournit un client de test Flask.
    Permet de faire des requêtes HTTP aux endpoints.
    """
    return app.test_client()


@pytest.fixture
def auth_headers(client):
    """
    Fixture qui fournit des headers d'authentification avec un token JWT valide.
    Simule un utilisateur connecté.
    """
    # Login avec l'utilisateur de test
    response = client.post('/api/auth/login', json={
        'username': 'testuser',
        'password': 'testpass'
    })

    data = response.get_json()
    token = data['data']['access_token']

    return {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }


@pytest.fixture
def admin_headers(client):
    """
    Fixture qui fournit des headers d'authentification admin.
    """
    # Login avec l'admin de test
    response = client.post('/api/auth/login', json={
        'username': 'admin',
        'password': 'admin123'
    })

    data = response.get_json()
    token = data['data']['access_token']

    return {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }


def setup_test_data():
    """
    Crée les données de test de base.
    """
    # Créer les branches
    branches = [
        Branch(name='Direction Générale', code='DG'),
        Branch(name='INTIA-Douala', code='DOUALA'),
        Branch(name='INTIA-Yaoundé', code='YAOUNDE')
    ]

    for branch in branches:
        db.session.add(branch)

    db.session.commit()

    # Créer un utilisateur admin
    dg_branch = Branch.query.filter_by(code='DG').first()

    admin = User(
        username='admin',
        email='admin@test.com',
        branch_id=dg_branch.id,
        role=User.ROLE_ADMIN,
        is_active=True
    )
    admin.set_password('admin123')
    db.session.add(admin)

    # Créer un utilisateur normal
    testuser = User(
        username='testuser',
        email='test@test.com',
        branch_id=dg_branch.id,
        role=User.ROLE_USER,
        is_active=True
    )
    testuser.set_password('testpass')
    db.session.add(testuser)

    db.session.commit()
