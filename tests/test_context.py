import pytest
from unittest.mock import AsyncMock, patch
from mcp_server.context import get_current_authorized_repos, authorized_repos_var, clear_local_mode_repos_cache

@pytest.fixture(autouse=True)
def clear_cache_before_test():
    """Fixture to ensure cache is cleared before each test."""
    clear_local_mode_repos_cache()
    yield

@pytest.mark.asyncio
async def test_get_current_authorized_repos_from_context():
    # Set context variable directly
    token_ctx = authorized_repos_var.set(["owner/repo1", "owner/repo2"])
    try:
        repos = await get_current_authorized_repos()
        assert repos == ["owner/repo1", "owner/repo2"]
    finally:
        authorized_repos_var.reset(token_ctx)

@pytest.mark.asyncio
async def test_get_current_authorized_repos_from_token(monkeypatch):
    # Ensure context variable is empty
    token_ctx = authorized_repos_var.set([])
    try:
        monkeypatch.setenv("AUDOCLYPHIA_TOKEN", "mock-token-abc")
        
        with patch("mcp_server.auth.verify_token_and_get_repos", new_callable=AsyncMock) as mock_verify:
            mock_verify.return_value = ["owner/repo_xyz"]
            
            repos = await get_current_authorized_repos()
            assert repos == ["owner/repo_xyz"]
            assert authorized_repos_var.get() == ["owner/repo_xyz"]
            mock_verify.assert_called_once_with("mock-token-abc")
    finally:
        authorized_repos_var.reset(token_ctx)

@pytest.mark.asyncio
async def test_get_current_authorized_repos_empty(monkeypatch):
    # Ensure context variable is empty and no environment token is set
    token_ctx = authorized_repos_var.set([])
    try:
        monkeypatch.delenv("AUDOCLYPHIA_TOKEN", raising=False)
        
        repos = await get_current_authorized_repos()
        assert repos == []
    finally:
        authorized_repos_var.reset(token_ctx)
