FROM python:3.11-slim

# Install uv from the official image
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# Copy dependency configuration
COPY pyproject.toml ./
RUN touch README.md

# Install dependencies using uv into the system python (no venv needed in docker)
RUN uv pip install --system --no-cache .

# Copy application source code
COPY src/ ./src/

ENV PYTHONPATH=/app/src

EXPOSE 8000

# Default command runs the SSE transport
CMD ["python", "-m", "mcp_server.main", "--transport", "sse", "--host", "0.0.0.0", "--port", "8000"]
