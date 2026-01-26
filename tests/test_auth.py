from conftest import client

def test_register_user():
    response = client.post("/auth/register", json = {
        "username": "test123",
        "email":"test@gmail.com",
        "password":"Testing123_"
    })

    assert response.status_code == 201
    assert response.json() == {"message":"User registered"}

def test_register_duplicate_username():
    response1 = client.post("/auth/register", json={
        "username":"test123",
        "email":"test@gmail.com",
        "password":"Test123_"
    })

    assert response1.status_code == 201

    response2 = client.post("/auth/register", json={
        "username":"test123",
        "email":"test1@gmail.com",
        "password":"Test123_"
    })

    assert response2.status_code == 409
    assert response2.json()["detail"] == "Username already exists"

def test_register_duplicate_email():
    response1 = client.post("/auth/register", json={
        "username":"test123",
        "email":"test@gmail.com",
        "password":"Test123_"
    })

    assert response1.status_code == 201

    response2 = client.post("/auth/register", json={
        "username":"test1234",
        "email":"test@gmail.com",
        "password":"Test123_"
    })
    
    assert response2.status_code == 409
    assert response2.json()["detail"] == "Email already in use"

def test_register_invalid_password_no_uppercase():
    response = client.post("/auth/register", json={
        "username" : "test123",
        "email" : "test@gmail.com",
        "password": "test123_"
    })

    assert response.status_code == 422

def test_login_success():
    response = client.post("/auth/register",json ={
        "username" : "test123",
        "email" : "test@gmail.com",
        "password" : "Test123_"
    })

    assert response.status_code == 201

    response2 = client.post("/auth/login", data={
        "username" : "test123",
        "password" : "Test123_"
    })

    assert response2.status_code == 200
    assert "access_token" in response2.json()
    assert response2.json()["token_type"] == "bearer"