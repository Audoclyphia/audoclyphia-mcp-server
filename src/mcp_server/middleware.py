import logging
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

logger = logging.getLogger("audoclyphia-mcp.middleware")

class AuthMiddleware(BaseHTTPMiddleware):
    """
    Middleware that intercepts incoming HTTP/SSE requests and validates the JWT Bearer token
    against the Platform-Backend to determine which repositories the user is authorized to query.
    """
    async def dispatch(self, request: Request, call_next) -> Response:
        # Allow preflight, root landing, and healthchecks to pass unauthenticated
        if request.method == "OPTIONS" or request.url.path in ["/", "/health"]:
            return await call_next(request)

        token = None
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split("Bearer ")[1].strip()
        else:
            token = request.query_params.get("token")

        if not token:
            logger.warning(f"Blocked unauthenticated request to {request.url.path}")
            return JSONResponse(
                {"detail": "Authentication required"},
                status_code=401
            )

        # Resolve authorized repos (utilizes caching internally)
        from .auth import verify_token_and_get_repos
        repos = await verify_token_and_get_repos(token)

        if not repos:
            logger.warning("Access denied: Token is invalid, expired, or has no repository permissions.")
            return JSONResponse(
                {"detail": "Access Denied: Invalid credentials or no authorized repositories found."},
                status_code=401
            )

        # Set the context variable so tools executing within this request scope can read the permissions
        from .context import authorized_repos_var
        token_ctx = authorized_repos_var.set(repos)
        
        try:
            response = await call_next(request)
            return response
        finally:
            # Reset the context variable to clean up the execution scope
            authorized_repos_var.reset(token_ctx)
