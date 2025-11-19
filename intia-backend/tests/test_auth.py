def test_health_endpoint(client):
    """Test que l'endpoint /health fonctionne."""
    response = client.get('/health')
    assert response.status_code == 200

    data = response.get_json()
    assert data['status'] == 'healthy'
    assert data['database'] == 'connected'


def test_register_user(client):
    """Test l'inscription d'un nouvel utilisateur."""
    response = client.post('/api/auth/register', json={
        'username': 'newuser',
        'email': 'newuser@test.com',
        'password': 'password123',
        'branch_id': 1
    })

    assert response.status_code == 201

    data = response.get_json()
    assert data['error'] is False
    assert data['user']['username'] == 'newuser'
    assert data['user']['email'] == 'newuser@test.com'


def test_register_duplicate_username(client):
    """Test qu'on ne peut pas créer deux utilisateurs avec le même username."""
    # Créer le premier utilisateur
    client.post('/api/auth/register', json={
        'username': 'duplicate',
        'email': 'user1@test.com',
        'password': 'password123',
        'branch_id': 1
    })

    # Essayer de créer un deuxième avec le même username
    response = client.post('/api/auth/register', json={
        'username': 'duplicate',
        'email': 'user2@test.com',
        'password': 'password123',
        'branch_id': 1
    })

    assert response.status_code == 400

    data = response.get_json()
    assert data['error'] is True
    assert 'already exists' in data['message'].lower()


def test_login_success(client):
    """Test une connexion réussie."""
    response = client.post('/api/auth/login', json={
        'username': 'testuser',
        'password': 'testpass'
    })

    assert response.status_code == 200

    data = response.get_json()
    assert data['error'] is False
    assert 'access_token' in data['data']
    assert 'refresh_token' in data['data']
    assert data['data']['user']['username'] == 'testuser'


def test_login_invalid_credentials(client):
    """Test une connexion avec des identifiants invalides."""
    response = client.post('/api/auth/login', json={
        'username': 'testuser',
        'password': 'wrongpassword'
    })

    assert response.status_code == 401

    data = response.get_json()
    assert data['error'] is True


def test_get_current_user(client, auth_headers):
    """Test la récupération de l'utilisateur courant."""
    response = client.get('/api/auth/me', headers=auth_headers)

    assert response.status_code == 200

    data = response.get_json()
    assert data['error'] is False
    assert data['user']['username'] == 'testuser'


def test_get_current_user_no_auth(client):
    """Test que /me nécessite une authentification."""
    response = client.get('/api/auth/me')

    assert response.status_code == 401


def test_change_password(client, auth_headers):
    """Test le changement de mot de passe."""
    response = client.post('/api/auth/change-password',
                          headers=auth_headers,
                          json={
                              'old_password': 'testpass',
                              'new_password': 'newpassword123'
                          })

    assert response.status_code == 200

    data = response.get_json()
    assert data['error'] is False
    assert 'successfully' in data['message'].lower()


def test_change_password_wrong_old(client, auth_headers):
    """Test le changement de mot de passe avec mauvais ancien mot de passe."""
    response = client.post('/api/auth/change-password',
                          headers=auth_headers,
                          json={
                              'old_password': 'wrongpassword',
                              'new_password': 'newpassword123'
                          })

    assert response.status_code == 400

    data = response.get_json()
    assert data['error'] is True
