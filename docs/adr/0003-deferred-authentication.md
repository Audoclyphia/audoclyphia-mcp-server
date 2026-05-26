# ADR-0003: Defer Authentication but Design Extensibly

**Date**: 2026-05-25
**Status**: accepted
**Deciders**: User, AI Assistant

## Context

The MCP server will eventually be exposed as an extra feature to end-users over the internet (via HTTP/SSE). This requires securing the endpoints. However, for immediate focused development and internal testing, implementing full OAuth/API Key management adds unnecessary friction.

## Decision

We will defer full authentication implementation for now, starting with an unauthenticated server. However, we will design the HTTP transport layer using middleware/extensible routing so authentication can be easily dropped in later.

## Alternatives Considered

### Alternative 1: Implement full API Key / OAuth now
- **Pros**: Secure by default from day one.
- **Cons**: Slows down the core development of the MCP tools. We don't yet have the infrastructure for API key generation in the Platform-Backend hooked up.
- **Why not**: Premature optimization.

## Consequences

### Positive
- Faster iteration loop for building and testing the core MCP tools (`query_codebase_graph`, `get_generated_docs`).

### Negative
- The HTTP/SSE port must NOT be exposed publicly until authentication is implemented.

### Risks
- If forgotten before production launch, the database could be scraped by unauthorized actors. Mitigation: Do not bind the port to `0.0.0.0` externally on production servers until the auth layer is built.
