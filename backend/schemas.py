from typing import Any, Optional, Dict, List
from pydantic import BaseModel, Field

class NodeData(BaseModel):
    id: str
    label: str
    type: Optional[str] = None
    typeId: Optional[str] = None
    emoji: Optional[str] = None
    flowName: Optional[str] = "default"
    config: Dict[str, Any] = Field(default_factory=dict)

class Node(BaseModel):
    id: str
    type: str = "agent"
    position: Optional[Dict[str, float]] = None
    data: NodeData

class Edge(BaseModel):
    id: str
    source: str
    target: str
    label: Optional[str] = None
    sourceHandle: Optional[str] = None
    targetHandle: Optional[str] = None
    data: Dict[str, Any] = Field(default_factory=dict)

class Flow(BaseModel):
    name: str = "default"
    description: Optional[str] = None
    nodes: List[Node]
    edges: List[Edge]

class FlowMeta(BaseModel):
    name: str
    description: Optional[str] = None
    nodes: int
    edges: int
    updated: int

class RunRequest(BaseModel):
    flow: Optional[Flow] = None
    start_node_id: Optional[str] = None
    single_id: Optional[str] = None
    from_here: Optional[bool] = False
    context: Dict[str, Any] = Field(default_factory=dict)
    debug: Optional[bool] = False
    simulation: Optional[bool] = False
    flow_name: Optional[str] = None

class ImportRequest(BaseModel):
    flow: Flow

class SaveFlowRequest(BaseModel):
    flow: Flow

class RenameFlowRequest(BaseModel):
    old_name: str
    new_name: str
    description: Optional[str] = None

class DeleteFlowRequest(BaseModel):
    name: str