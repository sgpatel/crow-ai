from typing import Any, Optional, Dict, List
from pydantic import BaseModel, Field, model_validator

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

# Chat-based flow build schemas
class ChatMessage(BaseModel):
    role: str  # 'user' or 'assistant' or 'system'
    content: str

class FlowDiff(BaseModel):
    add_nodes: List[Node] = Field(default_factory=list)
    add_edges: List[Edge] = Field(default_factory=list)
    update_nodes: List[Node] = Field(default_factory=list)  # nodes with same id; only data/position used
    remove_node_ids: List[str] = Field(default_factory=list)
    remove_edge_ids: List[str] = Field(default_factory=list)

class ChatBuildRequest(BaseModel):
    history: List[ChatMessage]
    current_flow: Flow

class ChatBuildResponse(BaseModel):
    messages: List[ChatMessage]
    diff: Optional[FlowDiff] = None
    explanation: Optional[str] = None

# Flow Generation schemas
class GenerateFlowRequest(BaseModel):
    requirements: str = Field(..., description="Natural language description of the flow requirements")
    flow_name: Optional[str] = Field(None, description="Optional name for the generated flow")
    agents_count: Optional[int] = Field(None, description="Suggested number of agents/nodes", ge=1, le=15)
    include_payment: Optional[bool] = Field(False, description="Whether to include payment processing")
    include_confirmation: Optional[bool] = Field(True, description="Whether to include confirmation steps")

class ValidateFlowRequest(BaseModel):
    flow: Flow = Field(..., description="Flow to validate")
    strict_mode: Optional[bool] = Field(False, description="Enable strict validation rules")

class GenerateFlowResponse(BaseModel):
    success: bool
    flow: Optional[Flow] = None
    validation_results: Dict[str, Any] = Field(default_factory=dict)
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    suggestions: List[str] = Field(default_factory=list)

# Phase-1: Validation models and run status
class VectorsUpsertRequest(BaseModel):
    id: Optional[str] = None
    text: Optional[str] = None
    vector: Optional[List[float]] = None
    payload: Optional[Dict[str, Any]] = None

    @model_validator(mode="after")
    def _check_input(self):
        if self.text is None and self.vector is None:
            raise ValueError("either text or vector is required")
        return self

class VectorsQueryRequest(BaseModel):
    text: Optional[str] = None
    vector: Optional[List[float]] = None
    topK: int = 5

    @model_validator(mode="after")
    def _check_input(self):
        if self.text is None and self.vector is None:
            raise ValueError("either text or vector is required")
        return self

class ACPRegisterRequest(BaseModel):
    meta: Dict[str, Any] = Field(default_factory=dict)

class ACPSendRequest(BaseModel):
    payload: Dict[str, Any] = Field(default_factory=dict)

class RunStatus(BaseModel):
    runId: str
    status: str  # running|completed|cancelled|error
    started: int
    ended: Optional[int] = None
    flowName: Optional[str] = None
    error: Optional[str] = None
    lastMessage: Optional[str] = None