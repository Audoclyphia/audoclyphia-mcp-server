from contextvars import ContextVar
import os
from typing import List, Optional

# Context variable to hold authorized repository names (owner/repo) for the current task context
authorized_repos_var: ContextVar[List[str]] = ContextVar("authorized_repos", default=[])

_local_mode_repos_cache: Optional[List[str]] = None

def clear_local_mode_repos_cache():
    global _local_mode_repos_cache
    _local_mode_repos_cache = None

async def get_current_authorized_repos() -> List[str]:
    """
    Retrieves the list of authorized repositories for the current execution context.
    
    If the context var is populated (SSE cloud mode), it returns those repos.
    If empty (local stdio mode), it attempts to resolve permissions using the 
    AUDOCLYPHIA_TOKEN environment variable and caches it locally.
    """
    global _local_mode_repos_cache

    repos = authorized_repos_var.get()
    if repos:
        return repos

    if _local_mode_repos_cache is not None:
        return _local_mode_repos_cache

    token = os.getenv("AUDOCLYPHIA_TOKEN")
    if token:
        from .auth import verify_token_and_get_repos
        repos = await verify_token_and_get_repos(token)
        if repos:
            _local_mode_repos_cache = repos
            authorized_repos_var.set(repos)
            return repos

    return []
