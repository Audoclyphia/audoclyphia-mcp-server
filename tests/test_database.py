import pytest
from unittest.mock import patch

from mcp_server.database import Neo4jClient

@pytest.mark.asyncio
async def test_neo4j_client_singleton():
    client1 = Neo4jClient()
    client2 = Neo4jClient()
    assert client1 is client2

@pytest.mark.asyncio
async def test_neo4j_client_connect_close(mock_neo4j_env, mock_driver):
    # Create a fresh client instance for this test to avoid state pollution
    client = Neo4jClient()
    client._driver = None
    
    with patch("mcp_server.database.neo4j_client.AsyncGraphDatabase.driver", return_value=mock_driver):
        await client.connect()
        assert client._driver is mock_driver
        assert client.database == "neo4j"
        
        await client.close()
        assert client._driver is None

@pytest.mark.asyncio
async def test_neo4j_client_connect_when_already_connected(mock_neo4j_env, mock_driver):
    client = Neo4jClient()
    client._driver = mock_driver
    await client.connect()
    # It should return early without re-initializing the driver
    assert client._driver is mock_driver

@pytest.mark.asyncio
async def test_neo4j_client_driver_property_raises_runtime_error():
    client = Neo4jClient()
    client._driver = None
    with pytest.raises(RuntimeError) as excinfo:
        _ = client.driver
    assert "Neo4j driver is not connected. Call connect() first." in str(excinfo.value)

@pytest.mark.asyncio
async def test_neo4j_client_driver_property_success(mock_neo4j_env, mock_driver):
    client = Neo4jClient()
    client._driver = mock_driver
    assert client.driver is mock_driver


