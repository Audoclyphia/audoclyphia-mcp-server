import pytest
from unittest.mock import AsyncMock, patch

from mcp_server.database import neo4j_client

@pytest.fixture(autouse=True)
def mock_neo4j_env(monkeypatch):
    monkeypatch.setenv("NEO4J_URI", "neo4j://mock:7687")
    monkeypatch.setenv("NEO4J_USERNAME", "mock")
    monkeypatch.setenv("NEO4J_PASSWORD", "mock")
    monkeypatch.setenv("JWT_ACCESS_SECRET", "mock_secret_key")
    monkeypatch.setenv("PLATFORM_BACKEND_URL", "http://mock-backend")

@pytest.fixture(autouse=True)
def mock_auth_repos():
    from mcp_server.context import authorized_repos_var
    token_ctx = authorized_repos_var.set(["owner/repo1", "owner/repo2"])
    yield
    authorized_repos_var.reset(token_ctx)

@pytest.fixture
def mock_driver():
    driver = AsyncMock()
    # Mock verify_connectivity
    driver.verify_connectivity = AsyncMock()
    # Mock execute_query
    driver.execute_query = AsyncMock(return_value=([], None, None))
    return driver

@pytest.fixture
async def mock_neo4j_client(mock_driver):
    with patch("mcp_server.database.neo4j_client.AsyncGraphDatabase.driver", return_value=mock_driver):
        await neo4j_client.connect()
        yield neo4j_client
        await neo4j_client.close()
