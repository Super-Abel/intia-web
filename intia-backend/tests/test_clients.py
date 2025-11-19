def test_create_client(client, auth_headers):
    """Test la création d'un client."""
    response = client.post('/api/clients',
                          headers=auth_headers,
                          json={
                              'first_name': 'John',
                              'last_name': 'Doe',
                              'email': 'john.doe@test.com',
                              'phone': '+237600000000',
                              'address': '123 Main St',
                              'branch_id': 1
                          })

    assert response.status_code == 201

    data = response.get_json()
    assert data['error'] is False
    assert data['data']['first_name'] == 'John'
    assert data['data']['last_name'] == 'Doe'
    assert data['data']['email'] == 'john.doe@test.com'


def test_create_client_duplicate_email(client, auth_headers):
    """Test qu'on ne peut pas créer deux clients avec le même email."""
    # Créer le premier client
    client.post('/api/clients',
               headers=auth_headers,
               json={
                   'first_name': 'John',
                   'last_name': 'Doe',
                   'email': 'duplicate@test.com',
                   'branch_id': 1
               })

    # Essayer de créer un deuxième avec le même email
    response = client.post('/api/clients',
                          headers=auth_headers,
                          json={
                              'first_name': 'Jane',
                              'last_name': 'Smith',
                              'email': 'duplicate@test.com',
                              'branch_id': 1
                          })

    assert response.status_code == 400

    data = response.get_json()
    assert data['error'] is True


def test_list_clients(client, auth_headers):
    """Test la récupération de la liste des clients."""
    # Créer quelques clients
    for i in range(3):
        client.post('/api/clients',
                   headers=auth_headers,
                   json={
                       'first_name': f'Client{i}',
                       'last_name': f'Test{i}',
                       'email': f'client{i}@test.com',
                       'branch_id': 1
                   })

    # Récupérer la liste
    response = client.get('/api/clients', headers=auth_headers)

    assert response.status_code == 200

    data = response.get_json()
    assert data['error'] is False
    assert len(data['data']['items']) == 3
    assert 'pagination' in data['data']


def test_get_client_by_id(client, auth_headers):
    """Test la récupération d'un client par ID."""
    # Créer un client
    create_response = client.post('/api/clients',
                                  headers=auth_headers,
                                  json={
                                      'first_name': 'John',
                                      'last_name': 'Doe',
                                      'email': 'john@test.com',
                                      'branch_id': 1
                                  })

    client_id = create_response.get_json()['data']['id']

    # Récupérer le client
    response = client.get(f'/api/clients/{client_id}', headers=auth_headers)

    assert response.status_code == 200

    data = response.get_json()
    assert data['error'] is False
    assert data['data']['id'] == client_id
    assert data['data']['email'] == 'john@test.com'


def test_update_client(client, auth_headers):
    """Test la mise à jour d'un client."""
    # Créer un client
    create_response = client.post('/api/clients',
                                  headers=auth_headers,
                                  json={
                                      'first_name': 'John',
                                      'last_name': 'Doe',
                                      'email': 'john@test.com',
                                      'branch_id': 1
                                  })

    client_id = create_response.get_json()['data']['id']

    # Mettre à jour
    response = client.put(f'/api/clients/{client_id}',
                         headers=auth_headers,
                         json={
                             'first_name': 'Johnny',
                             'phone': '+237699999999'
                         })

    assert response.status_code == 200

    data = response.get_json()
    assert data['error'] is False
    assert data['data']['first_name'] == 'Johnny'
    assert data['data']['phone'] == '+237699999999'


def test_delete_client(client, auth_headers):
    """Test la suppression d'un client."""
    # Créer un client
    create_response = client.post('/api/clients',
                                  headers=auth_headers,
                                  json={
                                      'first_name': 'John',
                                      'last_name': 'Doe',
                                      'email': 'todelete@test.com',
                                      'branch_id': 1
                                  })

    client_id = create_response.get_json()['data']['id']

    # Supprimer
    response = client.delete(f'/api/clients/{client_id}', headers=auth_headers)

    assert response.status_code == 204

    # Vérifier que le client n'existe plus
    get_response = client.get(f'/api/clients/{client_id}', headers=auth_headers)
    assert get_response.status_code == 400  # ValueError converti en 400


def test_search_clients(client, auth_headers):
    """Test la recherche de clients."""
    # Créer des clients
    client.post('/api/clients',
               headers=auth_headers,
               json={
                   'first_name': 'Alice',
                   'last_name': 'Smith',
                   'email': 'alice@test.com',
                   'branch_id': 1
               })

    client.post('/api/clients',
               headers=auth_headers,
               json={
                   'first_name': 'Bob',
                   'last_name': 'Johnson',
                   'email': 'bob@test.com',
                   'branch_id': 1
               })

    # Rechercher
    response = client.get('/api/clients?search=Alice', headers=auth_headers)

    assert response.status_code == 200

    data = response.get_json()
    assert data['error'] is False
    assert len(data['data']['items']) >= 1
    assert any('alice' in item['email'].lower() for item in data['data']['items'])
