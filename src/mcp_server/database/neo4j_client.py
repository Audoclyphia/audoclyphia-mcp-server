import asyncio
import logging
import os
from typing import Optional

from dotenv import load_dotenv
from neo4j import AsyncGraphDatabase, AsyncDriver

logger = logging.getLogger("audoclyphia-mcp.database")

# Load environment variables from .env file
load_dotenv()

class Neo4jClient:
    """Singleton client for connecting to Neo4j using AsyncGraphDatabase."""
    
    _instance: Optional["Neo4jClient"] = None
    _driver: Optional[AsyncDriver] = None
    _database: str = "neo4j"

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Neo4jClient, cls).__new__(cls)
        return cls._instance

    async def connect(self):
        """Initialize the async driver."""
        if self._driver is not None:
            return

        uri = os.getenv("NEO4J_URI", "neo4j://localhost:7687")
        user = os.getenv("NEO4J_USERNAME", "neo4j")
        password = os.getenv("NEO4J_PASSWORD", "password")
        self._database = os.getenv("NEO4J_DATABASE", "neo4j")

        self._driver = AsyncGraphDatabase.driver(uri, auth=(user, password))
        
        max_retries = int(os.getenv("NEO4J_CONNECT_RETRIES", "5"))
        retry_delay = float(os.getenv("NEO4J_CONNECT_RETRY_DELAY", "2.0"))

        for attempt in range(1, max_retries + 1):
            try:
                await self._driver.verify_connectivity()
                logger.info("Connected to Neo4j successfully.")
                return
            except Exception as e:
                logger.warning(
                    f"Neo4j connection attempt {attempt}/{max_retries} failed: {e}. "
                    f"Retrying in {retry_delay}s..."
                )
                if attempt == max_retries:
                    # Clean up the driver to avoid leaks
                    await self._driver.close()
                    self._driver = None
                    raise
                await asyncio.sleep(retry_delay)
                # Exponential backoff
                retry_delay *= 1.5

    async def close(self):
        """Close the async driver."""
        if self._driver is not None:
            await self._driver.close()
            self._driver = None

    @property
    def driver(self) -> AsyncDriver:
        if self._driver is None:
            raise RuntimeError("Neo4j driver is not connected. Call connect() first.")
        return self._driver

    @property
    def database(self) -> str:
        return self._database

# Create a singleton instance
neo4j_client = Neo4jClient()
