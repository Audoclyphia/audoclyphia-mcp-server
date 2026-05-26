import pytest
from unittest.mock import AsyncMock, patch
from neo4j.exceptions import Neo4jError

from mcp_server.tools.codebase import query_codebase_graph

@pytest.mark.asyncio
async def test_query_codebase_graph_no_results(mock_neo4j_client, mock_driver):
    mock_driver.execute_query.return_value = ([], None, None)
    
    result = await query_codebase_graph("MyClass")
    assert "No relationships found" in result

@pytest.mark.asyncio
async def test_query_codebase_graph_with_results(mock_neo4j_client, mock_driver):
    # Mock a neo4j record
    mock_record = {
        "source_labels": ["Class"],
        "source_name": "MyClass",
        "rel_type": "DEPENDS_ON",
        "target_labels": ["Module"],
        "target_name": "MyModule"
    }
    mock_driver.execute_query.return_value = ([mock_record], None, None)
    
    result = await query_codebase_graph("MyClass")
    assert "Graph relationships for 'MyClass':" in result
    assert "(Class: MyClass) -[DEPENDS_ON]-> (Module: MyModule)" in result

@pytest.mark.asyncio
@patch("mcp_server.tools.codebase.get_current_authorized_repos")
async def test_query_codebase_graph_access_denied(mock_get_repos):
    mock_get_repos.return_value = []
    result = await query_codebase_graph("MyClass")
    assert "Access denied" in result

class MockNeo4jError(Neo4jError):
    def __init__(self, message):
        super().__init__()
        self._message = message

    @property
    def message(self):
        return self._message


@pytest.mark.asyncio
async def test_query_codebase_graph_database_error(mock_neo4j_client, mock_driver):
    # Create a mock execute_query that raises Neo4jError with a custom message
    err = MockNeo4jError("Mock Neo4j error message")
    mock_driver.execute_query.side_effect = err
    result = await query_codebase_graph("MyClass")
    assert "Database error occurred" in result
    assert "Mock Neo4j error message" in result



