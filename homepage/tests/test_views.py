def test_homepage_opens(client, db):
    response = client.get('/')

    assert response.status_code == 200


def test_homepage_uses_expected_template(client, db):
    response = client.get('/')

    assert response.status_code == 200
    assert 'homepage/index.html' in [
        template.name for template in response.templates
    ]
