from dataclasses import dataclass
from typing import Any, Dict, Optional

@dataclass
class AgentResult:
    name: str
    data: Dict[str, Any]
    notes: Optional[str] = None