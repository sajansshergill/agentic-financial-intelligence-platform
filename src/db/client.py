from dataclasses import dataclass
from typing import Any, Dict, List, Optional
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from .config import DB_URL

@dataclass
class DBClient:
    engine: Engine
    
    @classmethod
    def from_env(cls) -> "DBClient":
        return cls(engine=create_engine(DB_URL, future=True, pool_pre_ping=True))
    
    def run(self, sql: str, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        params = params or {}
        with self.engine.begin() as conn:
            res = conn.execute(text(sql), params)
            if res.returns_rows:
                cols = res.keys()
                return [dict(zip(cols, row)) for row in res.fetchall()]
            return []
        