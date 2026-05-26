import pytest
import sys
from unittest.mock import AsyncMock, MagicMock, patch
from mcp_server.main import lifespan, main

@pytest.mark.asyncio
async def test_lifespan_success():
    with patch("mcp_server.main.neo4j_client") as mock_client:
        mock_client.connect = AsyncMock()
        mock_client.close = AsyncMock()
        
        async with lifespan(None):
            pass
            
        mock_client.connect.assert_called_once()
        mock_client.close.assert_called_once()

@pytest.mark.asyncio
async def test_lifespan_failure():
    with patch("mcp_server.main.neo4j_client") as mock_client:
        mock_client.connect = AsyncMock(side_effect=RuntimeError("Connection failed"))
        
        with pytest.raises(RuntimeError) as excinfo:
            async with lifespan(None):
                pass
        assert "Connection failed" in str(excinfo.value)

@patch("mcp_server.main.mcp")
@patch("sys.argv", ["mcp_server", "--transport", "stdio"])
def test_main_stdio(mock_mcp):
    main()
    mock_mcp.run.assert_called_once_with(transport="stdio")

@patch("mcp_server.main.mcp")
@patch("uvicorn.run")
@patch("sys.argv", ["mcp_server", "--transport", "sse", "--host", "127.0.0.1", "--port", "9000"])
def test_main_sse(mock_uvicorn_run, mock_mcp):
    mock_app = MagicMock()
    mock_mcp.sse_app.return_value = mock_app
    
    main()
    
    mock_mcp.sse_app.assert_called_once()
    mock_app.add_middleware.assert_called_once()
    mock_uvicorn_run.assert_called_once_with(mock_app, host="127.0.0.1", port=9000)
