import pytest
from database import get_connection, release_connection
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

@pytest.fixture(autouse=True)
def database_reset():
    connection = get_connection()
    cur = connection.cursor()

    cur.execute("TRUNCATE users,posts,comments,likes RESTART IDENTITY CASCADE")

    connection.commit()
    cur.close()
    
    release_connection(connection)
    yield

@pytest.fixture
def auth_headers():
    client.post("/auth/register", json={
        "username" : "test123",
        "email" : "test@gmail.com",
        "password" : "Test123_"
    })

    login_response = client.post("/auth/login", data ={
        "username" : "test123",
        "password" : "Test123_"
    })

    token = login_response.json()["access_token"]

    return {"Authorization" : f"Bearer {token}"}

@pytest.fixture
def second_user_headers():
    client.post("/auth/register", json={
        "username" : "test456",
        "email" : "test2@gmail.com",
        "password" : "Test456_"
    })

    login_response =  client.post("/auth/login", data = {
        "username" : "test456",
        "password" : "Test456_"
    })

    token = login_response.json()["access_token"]

    return {"Authorization" : f"Bearer {token}"}