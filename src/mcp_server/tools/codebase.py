from neo4j.exceptions import Neo4jError
from ..database import neo4j_client
from ..context import get_current_authorized_repos

async def query_codebase_graph(entity_name: str) -> str:
    """
    Query the Neo4j Knowledge Graph to find how files, classes, or modules relate to the given entity.
    
    Args:
        entity_name: The name of the file, class, or module to search for.
    """
    authorized_repos = await get_current_authorized_repos()
    if not authorized_repos:
        return "Access denied: No repository authorizations found for the current session."

    driver = neo4j_client.driver
    database = neo4j_client.database
    
    query = """
    MATCH (n)
    WHERE n.repo_id IN $authorized_repos
      AND n.name IS NOT NULL 
      AND toLower(n.name) CONTAINS toLower($entity_name)
    MATCH (n)-[r]-(m)
    WHERE m.repo_id IN $authorized_repos
    RETURN labels(n) AS source_labels, n.name AS source_name, 
           type(r) AS rel_type, 
           labels(m) AS target_labels, m.name AS target_name
    LIMIT 20
    """
    
    try:
        records, summary, _ = await driver.execute_query(
            query,
            entity_name=entity_name,
            authorized_repos=authorized_repos,
            database_=database
        )
        
        if not records:
            return f"No relationships found in the codebase graph for '{entity_name}'."
            
        result_lines = [f"Graph relationships for '{entity_name}':"]
        for record in records:
            src_lbl = record.get("source_labels", ["Unknown"])[0] if record.get("source_labels") else "Unknown"
            src_name = record.get("source_name", "Unknown")
            rel = record.get("rel_type", "RELATED_TO")
            tgt_lbl = record.get("target_labels", ["Unknown"])[0] if record.get("target_labels") else "Unknown"
            tgt_name = record.get("target_name", "Unknown")
            
            result_lines.append(f"- ({src_lbl}: {src_name}) -[{rel}]-> ({tgt_lbl}: {tgt_name})")
            
        return "\n".join(result_lines)
        
    except Neo4jError as e:
        return f"Database error occurred: {e.message}"
