
from __future__ import annotations
from typing import Dict, Any, List, Optional, Tuple
import time, numpy as np, hashlib

# ----------- MCP: Model Context Protocol (very lightweight) -----------
# Sessions hold: persona, memory, resources, and scratch variables
class MCPStore:
    def __init__(self):
        self.sessions: Dict[str, Dict[str, Any]] = {}

    def get(self, sid: str) -> Dict[str, Any]:
        return self.sessions.setdefault(sid, {"persona":{}, "memory":{}, "resources":{}, "vars":{}})

    def set_persona(self, sid: str, persona: Dict[str, Any]):
        self.get(sid)["persona"] = persona

    def set_memory(self, sid: str, key: str, value: Any):
        self.get(sid)["memory"][key] = value

    def set_var(self, sid: str, key: str, value: Any):
        self.get(sid)["vars"][key] = value

    def add_resource(self, sid: str, name: str, payload: Any):
        self.get(sid)["resources"][name] = payload

mcp_store = MCPStore()

# ----------- ACP: Agent Communication Protocol (simple mailboxes) -----------
class ACPBus:
    def __init__(self):
        # agent_id -> list of messages
        self.inboxes: Dict[str, list[Dict[str, Any]]] = {}
        self.registry: Dict[str, Dict[str, Any]] = {}

    def register(self, agent_id: str, meta: Dict[str, Any]):
        self.registry[agent_id] = meta
        self.inboxes.setdefault(agent_id, [])

    def send(self, to_agent: str, msg: Dict[str, Any]):
        self.inboxes.setdefault(to_agent, []).append(msg)

    def receive(self, agent_id: str, max_n: int = 10) -> list[Dict[str, Any]]:
        box = self.inboxes.get(agent_id, [])
        msgs = box[:max_n]
        self.inboxes[agent_id] = box[max_n:]
        return msgs

acp_bus = ACPBus()

# ----------- Vector DB (toy: client-provided vector or hash embedding) -----------
def _hash_embed(text: str, dim: int = 256) -> np.ndarray:
    # Very lightweight, deterministic "embedding" using hashing of tokens
    vec = np.zeros(dim, dtype=np.float32)
    for tok in text.split():
        h = int(hashlib.md5(tok.encode("utf-8")).hexdigest(), 16)
        idx = h % dim
        vec[idx] += 1.0
    # L2 normalize
    n = np.linalg.norm(vec)
    if n > 0:
        vec = vec / n
    return vec

class VectorDB:
    def __init__(self, dim: int = 256):
        self.dim = dim
        self.items: Dict[str, np.ndarray] = {}
        self.payloads: Dict[str, Dict[str, Any]] = {}

    def upsert(self, _id: str, text: Optional[str] = None, vector: Optional[list[float]] = None, payload: Optional[Dict[str, Any]] = None):
        if vector is not None:
            v = np.array(vector, dtype=np.float32)
        elif text is not None:
            v = _hash_embed(text, self.dim)
        else:
            raise ValueError("either text or vector required")
        if v.shape[0] != self.dim:
            # pad or trim
            if v.shape[0] < self.dim:
                v = np.pad(v, (0, self.dim - v.shape[0]))
            else:
                v = v[:self.dim]
        # L2 normalize
        n = np.linalg.norm(v)
        if n > 0:
            v = v / n
        self.items[_id] = v
        self.payloads[_id] = payload or {"text": text}

    def query(self, text: Optional[str] = None, vector: Optional[list[float]] = None, top_k: int = 5) -> list[Tuple[str, float, Dict[str, Any]]]:
        if vector is not None:
            q = np.array(vector, dtype=np.float32)
        elif text is not None:
            q = _hash_embed(text, self.dim)
        else:
            raise ValueError("either text or vector required")
        n = np.linalg.norm(q)
        if n > 0:
            q = q / n
        results = []
        for _id, v in self.items.items():
            sim = float(np.dot(q, v))
            results.append((_id, sim, self.payloads.get(_id, {})))
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:top_k]

vector_db = VectorDB(dim=256)
