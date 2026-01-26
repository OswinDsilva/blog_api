from conftest import client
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