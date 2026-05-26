# ADR-0002: Use AsyncGraphDatabase for Neo4j

**Date**: 2026-05-25
**Status**: accepted
**Deciders**: User, AI Assistant

## Context

The MCP server needs to query the Neo4j Knowledge Graph. Because the MCP server uses an asynchronous event loop (especially when handling HTTP/SSE connections via Starlette/FastAPI), using synchronous blocking calls to the database can stall the event loop and degrade performance.

## Decision

We will use the Neo4j Python driver v6 with `AsyncGraphDatabase` as a singleton instantiated at startup, rather than the synchronous `GraphDatabase`.

## Alternatives Considered

### Alternative 1: Synchronous `GraphDatabase`
- **Pros**: Simpler code, easier to test.
- **Cons**: Blocks the Python `asyncio` event loop. Under concurrent load from multiple AI agents, the server would become unresponsive.
- **Why not**: MCP officially relies on `asyncio` in Python. Mixing blocking IO with asyncio is an anti-pattern.

## Consequences

### Positive
- Non-blocking I/O ensures the MCP server remains responsive to ping/healthchecks even while executing long Cypher queries.
- Adheres to the `neo4j-driver-python-skill` best practices.

### Negative
- Asynchronous code requires `await` everywhere and makes testing slightly more complex (requires `pytest-asyncio`).
