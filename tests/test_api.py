from httpx import AsyncClient

from tests.conftest import register_and_login


async def test_registration(client: AsyncClient):
    response = await client.post(
        "/auth/register",
        json={"email": "student@example.com", "password": "strong-password"},
    )
    assert response.status_code == 201
    assert response.json()["email"] == "student@example.com"
    assert "password" not in response.json()


async def test_login(client: AsyncClient):
    await client.post(
        "/auth/register",
        json={"email": "login@example.com", "password": "strong-password"},
    )
    response = await client.post(
        "/auth/login",
        data={"username": "login@example.com", "password": "strong-password"},
    )
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


async def test_create_project(client: AsyncClient):
    headers = await register_and_login(client, "creator@example.com")
    response = await client.post(
        "/projects",
        json={"name": "API", "description": "FastAPI homework"},
        headers=headers,
    )
    assert response.status_code == 201
    assert response.json()["name"] == "API"
    assert response.json()["owner_id"] > 0


async def test_update_project(client: AsyncClient):
    headers = await register_and_login(client, "owner@example.com")
    created = await client.post(
        "/projects",
        json={"name": "Old", "description": "Old description"},
        headers=headers,
    )
    project_id = created.json()["id"]
    response = await client.patch(
        f"/projects/{project_id}",
        json={"name": "Updated"},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["name"] == "Updated"
    assert response.json()["description"] == "Old description"


async def test_non_owner_cannot_access_project(client: AsyncClient):
    owner_headers = await register_and_login(client, "first@example.com")
    other_headers = await register_and_login(client, "second@example.com")
    created = await client.post(
        "/projects",
        json={"name": "Private", "description": "Owner only"},
        headers=owner_headers,
    )
    project_id = created.json()["id"]
    response = await client.get(f"/projects/{project_id}", headers=other_headers)
    assert response.status_code == 403


async def test_authentication_and_not_found_errors(client: AsyncClient):
    response = await client.get("/projects")
    assert response.status_code == 401

    headers = await register_and_login(client, "errors@example.com")
    response = await client.get("/projects/999999", headers=headers)
    assert response.status_code == 404
