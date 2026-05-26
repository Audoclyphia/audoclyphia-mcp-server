# ADR-0001: Use Python MCP SDK for Server

**Date**: 2026-05-25
**Status**: accepted
**Deciders**: User, AI Assistant

## Context

We need to build a Model Context Protocol (MCP) server to allow external AI coding assistants (Claude Code, Cursor, Antigravity) to access the Neo4j Knowledge Graph created by the Audoclyphia pipelines. We must choose the language and framework for this new microservice.

## Decision

We decided to use Python and the official `mcp` SDK to build a standalone `audoclyphia-mcp-server` microservice.

## Alternatives Considered

### Alternative 1: Node.js (TypeScript) MCP SDK
- **Pros**: The primary reference implementation of MCP is in TypeScript. It integrates well with the Platform-Backend stack.
- **Cons**: The core Neo4j queries and GraphRAG/indexing logic in Audoclyphia currently live in Python (`Indexing-pipeline` and `Multi-AI-Agents-System`). Rewriting these in TypeScript would duplicate effort.
- **Why not**: Duplicating business logic across languages increases maintenance burden and potential drift.

### Alternative 2: Embed inside existing `Multi-AI-Agents-System`
- **Pros**: Zero new repositories or services to spin up. Full access to existing Python code.
- **Cons**: Violates separation of concerns. The MCP server has specific networking transport requirements (stdio and SSE) that could conflict with or bloat the background worker system.
- **Why not**: The MCP server is a distinct ingress point for external agents; it should be scaled and secured independently.

## Consequences

### Positive
- Direct reuse of Neo4j schemas and queries from the Python pipelines.
- Clean separation of the MCP transport layer from core application logic.

### Negative
- A new microservice needs to be added to CI/CD and Docker compose.

### Risks
- The Python MCP SDK is slightly newer than the TypeScript one, though it is production-ready. We mitigate this by strictly following the official `mcp` package documentation.
