import os
import logging
from typing import List
import httpx
import jwt
from cachetools import TTLCache
from typing import List, Optional

logger = logging.getLogger("audoclyphia-mcp.auth")

# In-memory cache to store verified token -> list of repository identifiers (owner/repo)
# Cache capacity: 1024 concurrent tokens, 5-minute (300s) time-to-live
auth_cache = TTLCache(maxsize=1024, ttl=300)

def get_jwt_secret() -> str:
    return os.getenv("JWT_ACCESS_SECRET", "")

def get_backend_url() -> str:
    return os.getenv("PLATFORM_BACKEND_URL", "http://localhost:3001")

_http_client: Optional[httpx.AsyncClient] = None

def get_http_client() -> httpx.AsyncClient:
    global _http_client
    if _http_client is None:
        _http_client = httpx.AsyncClient(timeout=10.0)
    return _http_client

async def close_http_client():
    global _http_client
    if _http_client is not None:
        await _http_client.aclose()
        _http_client = None

async def verify_token_and_get_repos(token: str) -> List[str]:
    """
    Decodes the JWT using the secret key, verifies its validity,
    and calls the Platform-Backend APIs (forwarding the JWT) to fetch the user's
    authorized repositories. Results are cached in memory for efficiency.
    """
    if not token:
        logger.warning("No token provided for validation.")
        return []

    # 1. Check in-memory cache
    if token in auth_cache:
        logger.debug("Token permissions fetched from in-memory cache.")
        return auth_cache[token]

    # 2. Offline JWT validation
    jwt_secret = get_jwt_secret()
    backend_url = get_backend_url()
    
    if not jwt_secret:
        logger.error("JWT_ACCESS_SECRET environment variable is not configured.")
        return []

    try:
        # Decode and verify signature using HS256 (standard signature algorithm in Platform-Backend)
        payload = jwt.decode(token, jwt_secret, algorithms=["HS256"])
        user_id = payload.get("sub")
        if not user_id:
            logger.warning("JWT payload lacks 'sub' (user ID) claim.")
            return []
    except jwt.PyJWTError as e:
        logger.warning(f"Offline token validation failed: {e}")
        return []

    # 3. Retrieve repositories via Platform-Backend REST API (forwarding the Bearer token)
    headers = {"Authorization": f"Bearer {token}"}
    repo_list: List[str] = []

    try:
        client = get_http_client()
        # Fetch the user's projects
        projects_url = f"{backend_url}/api/projects"
        logger.info(f"Querying user projects at: {projects_url}")
        projects_resp = await client.get(projects_url, headers=headers)

        if projects_resp.status_code != 200:
            logger.error(f"Failed to fetch user projects. Code: {projects_resp.status_code}")
            return []

        # Format expected: { success: true, data: [ ... ], message: "..." }
        projects_payload = projects_resp.json()
        projects = projects_payload.get("data", [])
        if not isinstance(projects, list):
            logger.warning(f"Invalid projects data structure received: {projects_payload}")
            return []

        # For each project, fetch its assigned repositories
        for project in projects:
            project_id = project.get("id")
            if not project_id:
                continue

            repos_url = f"{backend_url}/api/projects/{project_id}/repos"
            logger.info(f"Querying project repositories at: {repos_url}")
            repos_resp = await client.get(repos_url, headers=headers)

            if repos_resp.status_code == 200:
                repos_payload = repos_resp.json()
                repos = repos_payload.get("data", [])
                if isinstance(repos, list):
                    for repo in repos:
                        repo_name = repo.get("fullName") or repo.get("full_name")
                        if repo_name:
                            repo_list.append(repo_name)
                else:
                    logger.warning(f"Invalid repos data structure for project {project_id}")

        # Deduplicate repository names
        unique_repos = list(set(repo_list))
        
        # Cache the repository authorizations
        auth_cache[token] = unique_repos
        logger.info(f"Successfully cached {len(unique_repos)} repos for user {user_id}")
        return unique_repos

    except httpx.RequestError as e:
        logger.error(f"Network request to backend failed: {e}")
    except Exception as e:
        logger.error(f"Unexpected authentication resolution error: {e}")

    return []
