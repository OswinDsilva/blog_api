from conftest import client
from database import get_connection, release_connection
import pytest

def test_create_post(auth_headers):
    response = client.post("/posts", 
        headers= auth_headers, 
        json ={
            "title" : "Test post title",
            "content" : "Testing post content"
    })

    assert response.status_code == 201
    assert response.json()["user_id"] == 1
    assert response.json()["title"] == "Test post title"
    assert response.json()["content"] == "Testing post content"
    assert "id" in response.json()


@pytest.mark.parametrize("title,content,expected_status", [
        ("Hi","Test content here", 422),
        ("x" * 201,"Test content here", 422),
        ("Test title","No", 422),
        ("Test tilte","x" * 10001, 422)
    ],
    ids = [
        "title_too_short",
        "title_too_long",
        "content_too_short",
        "content_too_long"
    ]
)
def test_create_post_validation(auth_headers,title,content,expected_status):
    response = client.post("/posts",
        headers = auth_headers,
        json = {"title":title,"content":content}
    )

    assert response.status_code == expected_status

def test_delete_post_not_owner(auth_headers,second_user_headers):
    create_reponse = client.post("/posts",
        headers=auth_headers,
        json = {"title":"Test title", "content":"Test content body"}
    )

    assert create_reponse.status_code == 201
    
    post_id = create_reponse.json()["id"]

    delete_response = client.delete(f"/posts/{post_id}",
        headers=second_user_headers
    )

    assert delete_response.status_code == 403
    assert delete_response.json()["detail"] == "Not authorized"

def test_delete_post_removes_from_database(auth_headers):
    create_reponse = client.post("/posts",
        headers=auth_headers,
        json = {"title":"Test title", "content":"Test content body"}
    )

    assert create_reponse.status_code == 201
    
    post_id = create_reponse.json()["id"]

    delete_response = client.delete(f"/posts/{post_id}",
        headers=auth_headers
    )

    assert delete_response.status_code == 204

    connection = get_connection()
    cur = connection.cursor()

    cur.execute("SELECT * FROM posts WHERE id = %s", (post_id,))
    row = cur.fetchone()

    cur.close()
    release_connection(connection)

    assert row is None

def test_get_posts_empty_database():
    response = client.get("/posts?limit=10")

    assert response.status_code == 200
    assert response.json()["data"] == []
    assert response.json()["pagination"]["next_cursor"] is None
    assert response.json()["pagination"]["has_more"] is False

def test_get_posts_exactly_at_limit(auth_headers):
    for i in range(5):
        client.post("/posts", 
            headers=auth_headers,
            json={"title":f"Hello world {i+1}","content":f"Hello world content {i+1}"}
        )
    
    response = client.get("/posts?limit=5")

    assert response.status_code == 200
    assert len(response.json()["data"]) == 5
    assert response.json()["pagination"]["has_more"] is False


def test_get_posts_has_more_pages(auth_headers):
    for i in range(6):
        client.post("/posts", 
            headers=auth_headers,
            json={"title":f"Hello world {i+1}","content":f"Hello world content {i+1}"}
        )
    
    response = client.get("/posts?limit=5")

    assert response.status_code == 200
    assert len(response.json()["data"]) == 5
    assert response.json()["pagination"]["has_more"] is True