from sqlalchemy.orm import Session
from ..db import MemoryItem

def memory_put(
    db: Session,
    namespace: str,
    key: str,
    value: str,
    ttl_seconds: int | None = None,
    provenance: dict | None = None,
) -> dict:
    row = MemoryItem(
        namespace=namespace,
        key=key,
        value=value,
        ttl_seconds=ttl_seconds,
        provenance_json=provenance,
    )
    db.add(row)
    db.commit()
    return {"stored": True, "namespace": namespace, "key": key}

def memory_search(
    db: Session,
    namespace: str,
    query: str,
    limit: int = 10,
) -> dict:
    # Simple substring search for MVP
    q = (
        db.query(MemoryItem)
        .filter(MemoryItem.namespace == namespace)
        .filter(MemoryItem.value.contains(query))
        .order_by(MemoryItem.created_at.desc())
        .limit(limit)
        .all()
    )
    items = [
        {
            "namespace": r.namespace,
            "key": r.key,
            "value": r.value,
            "created_at": r.created_at.isoformat(),
            "provenance": r.provenance_json,
        }
        for r in q
    ]
    return {"items": items, "count": len(items)}
