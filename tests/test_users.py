from conftest import client

def test_get_current_user(auth_headers):
    response = client.get("/user/me", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["username"] == "test123"
    assert response.json()["email"] == "test@gmail.com"
    assert "password_hash" not in response.json()

def test_current_user_without_token():
    response = client.get("/user/me")

    assert response.status_code == 401

def test_current_user_invalid_token():
    response = client.get("/user/me", headers={
        "Authorization" : "Bearer asdasdsadasdw"
    })

    assert response.status_code == 401
    assert "WWW-Authenticate" in response.headers