import pytest
import jwt
from unittest.mock import AsyncMock, MagicMock, patch
from starlette.testclient import TestClient
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Route

from mcp_server.auth import verify_token_and_get_repos, auth_cache
from mcp_server.middleware import AuthMiddleware
from mcp_server.context import authorized_repos_var

# --- Unit Tests for verify_token_and_get_repos ---

@pytest.fixture(autouse=True)
def clear_cache():
    auth_cache.clear()

@pytest.mark.asyncio
async def test_verify_token_empty():
    assert await verify_token_and_get_repos("") == []

@pytest.mark.asyncio
async def test_verify_token_invalid_jwt():
    assert await verify_token_and_get_repos("invalid.token.here") == []

@pytest.mark.asyncio
async def test_verify_token_valid_and_caching():
    token = jwt.encode({"sub": "user-123"}, "mock_secret_key", algorithm="HS256")
    
    mock_projects = {
        "success": True,
        "data": [{"id": "project-1"}]
    }
    mock_repos = {
        "success": True,
        "data": [{"fullName": "owner/repo1"}, {"fullName": "owner/repo2"}]
    }
    
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        resp_projects = MagicMock()
        resp_projects.status_code = 200
        resp_projects.json.return_value = mock_projects
        
        resp_repos = MagicMock()
        resp_repos.status_code = 200
        resp_repos.json.return_value = mock_repos
        
        mock_get.side_effect = [resp_projects, resp_repos]
        
        repos = await verify_token_and_get_repos(token)
        assert len(repos) == 2
        assert "owner/repo1" in repos
        assert "owner/repo2" in repos
        
        # Verify cache works (second call should not hit mock_get)
        mock_get.reset_mock()
        repos_cached = await verify_token_and_get_repos(token)
        assert repos_cached == repos
        mock_get.assert_not_called()

@pytest.mark.asyncio
async def test_verify_token_backend_failure():
    token = jwt.encode({"sub": "user-123"}, "mock_secret_key", algorithm="HS256")
    
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        resp_error = MagicMock()
        resp_error.status_code = 500
        mock_get.return_value = resp_error
        
        repos = await verify_token_and_get_repos(token)
        assert repos == []

@pytest.mark.asyncio
async def test_verify_token_missing_jwt_secret(monkeypatch):
    monkeypatch.delenv("JWT_ACCESS_SECRET", raising=False)
    repos = await verify_token_and_get_repos("some-token")
    assert repos == []

@pytest.mark.asyncio
async def test_verify_token_missing_sub_claim():
    token = jwt.encode({"not-sub": "user-123"}, "mock_secret_key", algorithm="HS256")
    repos = await verify_token_and_get_repos(token)
    assert repos == []

@pytest.mark.asyncio
async def test_verify_token_projects_not_list():
    token = jwt.encode({"sub": "user-123"}, "mock_secret_key", algorithm="HS256")
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        resp_projects = MagicMock()
        resp_projects.status_code = 200
        resp_projects.json.return_value = {"success": True, "data": "not-a-list"}
        mock_get.return_value = resp_projects
        
        repos = await verify_token_and_get_repos(token)
        assert repos == []

@pytest.mark.asyncio
async def test_verify_token_project_missing_id_and_invalid_repos():
    token = jwt.encode({"sub": "user-123"}, "mock_secret_key", algorithm="HS256")
    
    mock_projects = {
        "success": True,
        "data": [
            {"id": ""},  # project missing id
            {"id": "project-1"}
        ]
    }
    mock_repos_invalid = {
        "success": True,
        "data": "not-a-list"  # repos not a list
    }
    
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        resp_projects = MagicMock()
        resp_projects.status_code = 200
        resp_projects.json.return_value = mock_projects
        
        resp_repos = MagicMock()
        resp_repos.status_code = 200
        resp_repos.json.return_value = mock_repos_invalid
        
        mock_get.side_effect = [resp_projects, resp_repos]
        
        repos = await verify_token_and_get_repos(token)
        assert repos == []

@pytest.mark.asyncio
async def test_verify_token_request_error():
    token = jwt.encode({"sub": "user-123"}, "mock_secret_key", algorithm="HS256")
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        import httpx
        mock_get.side_effect = httpx.RequestError("Request failed")
        repos = await verify_token_and_get_repos(token)
        assert repos == []

@pytest.mark.asyncio
async def test_verify_token_unexpected_error():
    token = jwt.encode({"sub": "user-123"}, "mock_secret_key", algorithm="HS256")
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.side_effect = Exception("Unexpected error")
        repos = await verify_token_and_get_repos(token)
        assert repos == []


# --- Integration Tests for AuthMiddleware ---

async def dummy_endpoint(request):
    repos = authorized_repos_var.get()
    return JSONResponse({"repos": repos})

async def ok_endpoint(request):
    return JSONResponse({"status": "ok"})

test_app = Starlette(routes=[
    Route("/test", dummy_endpoint, methods=["GET", "OPTIONS"]),
    Route("/", ok_endpoint, methods=["GET", "OPTIONS"]),
    Route("/health", ok_endpoint, methods=["GET"])
])
test_app.add_middleware(AuthMiddleware)

def test_middleware_missing_header():
    client = TestClient(test_app)
    response = client.get("/test")
    assert response.status_code == 401
    assert "Authentication required" in response.json()["detail"]

@patch("mcp_server.auth.verify_token_and_get_repos")
def test_middleware_valid_auth(mock_verify):
    mock_verify.return_value = ["owner/repo1", "owner/repo2"]
    
    client = TestClient(test_app)
    response = client.get("/test", headers={"Authorization": "Bearer mock-token-123"})
    
    assert response.status_code == 200
    assert response.json()["repos"] == ["owner/repo1", "owner/repo2"]
    mock_verify.assert_called_once_with("mock-token-123")

@patch("mcp_server.auth.verify_token_and_get_repos")
def test_middleware_unauthorized_token(mock_verify):
    mock_verify.return_value = []
    
    client = TestClient(test_app)
    response = client.get("/test", headers={"Authorization": "Bearer bad-token"})
    
    assert response.status_code == 401
    assert "Access Denied" in response.json()["detail"]

def test_middleware_unauthenticated_paths():
    client = TestClient(test_app)
    
    # 1. OPTIONS request on restricted endpoint
    response = client.options("/test")
    assert response.status_code == 200
    
    # 2. GET on "/"
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    
    # 3. OPTIONS on "/"
    response = client.options("/")
    assert response.status_code == 200
    
    # 4. GET on "/health"
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

