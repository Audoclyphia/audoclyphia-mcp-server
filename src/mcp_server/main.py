import argparse
import asyncio
import logging
from contextlib import asynccontextmanager

from mcp.server.fastmcp import FastMCP

from .database import neo4j_client
from .tools import query_codebase_graph

# Configure basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("audoclyphia-mcp")

@asynccontextmanager
async def lifespan(server: FastMCP):
    """Lifecycle manager for the MCP server to handle Neo4j connection."""
    # FastMCP swallows stdout for logging in stdio mode sometimes, but let's log anyway.
    logger.info("Initializing Neo4j connection...")
    try:
        await neo4j_client.connect()
        logger.info("Connected to Neo4j successfully.")
    except Exception as e:
        logger.error(f"Failed to connect to Neo4j: {e}")
        # In stdio mode, failing to connect should still let the server start, 
        # but queries will fail. We'll raise to crash early if DB is completely down.
        raise
    
    yield
    
    logger.info("Closing HTTP client...")
    from .auth import close_http_client
    await close_http_client()
    
    logger.info("Closing Neo4j connection...")
    await neo4j_client.close()
    logger.info("Connection closed.")

# Initialize the FastMCP server
mcp = FastMCP("audoclyphia-mcp-server", lifespan=lifespan)

# Register tools directly
mcp.tool()(query_codebase_graph)

def main():
    """Entry point for the MCP server."""
    parser = argparse.ArgumentParser(description="Audoclyphia MCP Server")
    parser.add_argument(
        "--transport", 
        choices=["stdio", "sse"], 
        default="stdio", 
        help="Transport type to use (stdio for local, sse for remote)"
    )
    parser.add_argument(
        "--port", 
        type=int, 
        default=8000, 
        help="Port to run the SSE server on (if transport=sse)"
    )
    parser.add_argument(
        "--host", 
        type=str, 
        default="0.0.0.0", 
        help="Host to bind the SSE server on (if transport=sse)"
    )
    
    args = parser.parse_args()
    
    if args.transport == "stdio":
        mcp.run(transport="stdio")
    else:
        # For SSE transport, we get the underlying Starlette app,
        # attach our AuthMiddleware to intercept requests, and run using uvicorn.
        import uvicorn
        from .middleware import AuthMiddleware

        logger.info("Initializing Starlette SSE application...")
        app = mcp.sse_app()
        app.add_middleware(AuthMiddleware)

        logger.info(f"Starting MCP SSE server with authentication on {args.host}:{args.port}...")
        uvicorn.run(app, host=args.host, port=args.port)

if __name__ == "__main__":
    main()
