from fastapi import FastAPI, WebSocket, WebSocketDisconnect, UploadFile, File, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from typing import Dict, Any, Optional, List
import asyncio, json, os, uuid

from schemas import Flow, RunRequest, ImportRequest, SaveFlowRequest, RenameFlowRequest, DeleteFlowRequest, FlowMeta
from schemas import ChatBuildRequest, ChatBuildResponse, ChatMessage, FlowDiff, Node, Edge, NodeData
from schemas import VectorsUpsertRequest, VectorsQueryRequest, ACPRegisterRequest, ACPSendRequest, RunStatus
from schemas import GenerateFlowRequest, ValidateFlowRequest, GenerateFlowResponse
from flow_engine import broadcaster, run_flow
from flow_generator import flow_generator
from runs_db import init_runs_db, get_runs_db
from utils import now_ms

app = FastAPI(title="Agent Orchestrator Backend")

run_tasks: Dict[str, asyncio.Task] = {}
run_cancels: Dict[str, asyncio.Event] = {}
run_status: Dict[str, RunStatus] = {}
run_logs: Dict[str, List[Dict[str, Any]]] = {}
RUN_LOG_LIMIT = 500

# CORS for local dev
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

STORE_DIR = os.path.join(os.path.dirname(__file__), "flows")
os.makedirs(STORE_DIR, exist_ok=True)
ACTIVE_PATH = os.path.join(STORE_DIR, "active_flow.json")
FLOWS_DIR = os.path.join(STORE_DIR, "named")
os.makedirs(FLOWS_DIR, exist_ok=True)

# In-memory flow cache
_flow_cache: Optional[Dict[str, Any]] = None
_current_flow_name: Optional[str] = None

def load_flow_from_disk() -> Optional[Dict[str, Any]]:
    global _flow_cache
    if os.path.exists(ACTIVE_PATH):
        with open(ACTIVE_PATH, "r", encoding="utf-8") as f:
            _flow_cache = json.load(f)
    return _flow_cache

def save_flow_to_disk(flow: Dict[str, Any]):
    with open(ACTIVE_PATH, "w", encoding="utf-8") as f:
        json.dump(flow, f, indent=2, ensure_ascii=False)

def flow_path(name: str) -> str:
    safe = name.replace('..','_').replace('/','_')
    return os.path.join(FLOWS_DIR, f"{safe}.json")

def list_flows() -> list[FlowMeta]:
    metas = []
    for fn in os.listdir(FLOWS_DIR):
        if not fn.endswith('.json'): continue
        path = os.path.join(FLOWS_DIR, fn)
        try:
            with open(path,'r',encoding='utf-8') as f:
                j = json.load(f)
            metas.append(FlowMeta(name=j.get('name') or fn[:-5], description=j.get('description'), nodes=len(j.get('nodes',[])), edges=len(j.get('edges',[])), updated=int(os.path.getmtime(path)*1000)))
        except Exception:
            continue
    metas.sort(key=lambda m: m.updated, reverse=True)
    return metas

@app.on_event("startup")
async def startup_event():
    # load last active flow
    load_flow_from_disk()
    # init runs db (SQLite under backend/data/runs.db)
    data_dir = os.path.join(os.path.dirname(__file__), "data")
    os.makedirs(data_dir, exist_ok=True)
    init_runs_db(os.path.join(data_dir, "runs.db"))

@app.get("/health")
async def health():
    return {"ok": True, "time": now_ms()}

@app.get('/flows')
async def flows_list():
    return { 'active': _current_flow_name, 'flows': [m.model_dump() for m in list_flows()] }

@app.get('/flows/active')
async def flows_active():
    return _flow_cache or load_flow_from_disk() or {"name":"default","nodes":[],"edges":[]}

@app.post('/flows/active')
async def flows_set_active(name: str):
    p = flow_path(name)
    if not os.path.exists(p):
        return JSONResponse({'error':'not found'}, status_code=404)
    with open(p,'r',encoding='utf-8') as f:
        flow = json.load(f)
    global _flow_cache, _current_flow_name
    _flow_cache = flow
    _current_flow_name = flow.get('name') or name
    save_flow_to_disk(flow)
    return {'status':'ok','name': _current_flow_name}

@app.get('/flows/export')
async def flows_export():
    return _flow_cache or load_flow_from_disk() or {"name":"default","nodes":[],"edges":[]}

@app.get('/flows/{name}')
async def flows_get(name: str):
    p = flow_path(name)
    if not os.path.exists(p):
        return JSONResponse({'error':'not found'}, status_code=404)
    with open(p,'r',encoding='utf-8') as f:
        return json.load(f)

@app.post('/flows/save')
async def flows_save(req: SaveFlowRequest):
    global _current_flow_name, _flow_cache
    flow = req.flow.model_dump()
    flow['name'] = flow.get('name') or 'unnamed'
    with open(flow_path(flow['name']), 'w', encoding='utf-8') as f:
        json.dump(flow, f, indent=2, ensure_ascii=False)
    # also set active
    _flow_cache = flow
    _current_flow_name = flow['name']
    save_flow_to_disk(flow)
    return {'status':'ok','name': flow['name']}

@app.post('/flows/rename')
async def flows_rename(req: RenameFlowRequest):
    old_p = flow_path(req.old_name)
    if not os.path.exists(old_p):
        return JSONResponse({'error':'old flow not found'}, status_code=404)
    with open(old_p,'r',encoding='utf-8') as f: data = json.load(f)
    data['name'] = req.new_name
    if req.description is not None:
        data['description'] = req.description
    new_p = flow_path(req.new_name)
    with open(new_p,'w',encoding='utf-8') as f: json.dump(data,f,indent=2,ensure_ascii=False)
    if req.old_name != req.new_name:
        try: os.remove(old_p)
        except: pass
    # if renamed active, update cache and active file
    global _flow_cache, _current_flow_name
    if _current_flow_name == req.old_name:
        _current_flow_name = req.new_name
        _flow_cache = data
        save_flow_to_disk(data)
    return {'status':'ok','name': req.new_name}

@app.post('/flows/import')
async def flows_import(req: ImportRequest):
    flow = req.flow.model_dump()
    with open(flow_path(flow.get('name') or 'imported'), 'w', encoding='utf-8') as f:
        json.dump(flow, f, indent=2, ensure_ascii=False)
    # set active as imported
    global _flow_cache, _current_flow_name
    _flow_cache = flow
    _current_flow_name = flow.get('name') or 'imported'
    save_flow_to_disk(flow)
    return {'status':'ok','name': _current_flow_name}

@app.post('/flows/generate')
async def flows_generate(req: GenerateFlowRequest) -> GenerateFlowResponse:
    """Generate a new flow based on natural language requirements"""
    try:
        response = flow_generator.generate_flow(req)
        
        # If successful, optionally save the flow
        if response.success and response.flow:
            flow_data = response.flow.model_dump()
            with open(flow_path(response.flow.name), 'w', encoding='utf-8') as f:
                json.dump(flow_data, f, indent=2, ensure_ascii=False)
            
            # Set as active flow
            global _flow_cache, _current_flow_name
            _flow_cache = flow_data
            _current_flow_name = response.flow.name
            save_flow_to_disk(flow_data)
        
        return response
    except Exception as e:
        return GenerateFlowResponse(
            success=False,
            errors=[f"Flow generation failed: {str(e)}"]
        )

@app.post('/flows/validate')
async def flows_validate(req: ValidateFlowRequest) -> Dict[str, Any]:
    """Validate a flow structure and return detailed analysis"""
    try:
        validation_results = flow_generator.validate_flow(req)
        return {
            "success": True,
            "validation": validation_results
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "validation": {
                "valid": False,
                "errors": [f"Validation failed: {str(e)}"]
            }
        }

# Back-compat handler if routers or proxies hit /flows/export via /flows/{name}
@app.get('/flows/activate/{name}')
async def flows_activate_compat(name: str):
    # compatibility shim for earlier frontend; activate and return OK
    p = flow_path(name)
    if not os.path.exists(p):
        return JSONResponse({'error':'not found'}, status_code=404)
    with open(p,'r',encoding='utf-8') as f:
        flow = json.load(f)
    global _flow_cache, _current_flow_name
    _flow_cache = flow
    _current_flow_name = flow.get('name') or name
    save_flow_to_disk(flow)
    return {'status':'ok','name': _current_flow_name}

# Heuristic helpers for chat-based flow building

def _heuristic_nodes_from_text(text: str) -> list[str]:
    t = text.lower()
    seq: list[str] = []
    def add_unique(x: str):
        if x not in seq: seq.append(x)
    if any(k in t for k in ['trigger','start','begin']): add_unique('trigger')
    if 'require' in t or 'intake' in t or 'spec' in t: add_unique('requirement')
    if 'high-level' in t or 'architecture' in t or 'hld' in t: add_unique('hld')
    if 'low-level' in t or 'design' in t or 'lld' in t: add_unique('lld')
    if 'code' in t or 'implement' in t or 'build' in t: add_unique('coding')
    if 'unit test' in t or 'junit' in t or 'test case' in t: add_unique('junit')
    if 'qa' in t or 'automate' in t or 'end-to-end' in t: add_unique('qa')
    if 'review' in t or 'analyz' in t or 'inspect' in t: add_unique('review')
    if 'vector' in t or 'retrieve' in t or 'semantic' in t: add_unique('vector_query')
    if 'store' in t or 'memory' in t or 'persist' in t: add_unique('vector_upsert')
    if 'http' in t or 'api' in t or 'fetch' in t: add_unique('http')
    if 'tool' in t or 'script' in t or 'shell' in t or 'python' in t: add_unique('tool')
    if 'branch' in t or 'split' in t or 'parallel' in t: add_unique('branching')
    if 'if ' in t or 'condition' in t: add_unique('condition')
    if 'send' in t and 'acp' in t: add_unique('acp_send')
    if 'receive' in t and 'acp' in t: add_unique('acp_recv')
    if not seq:
        add_unique('trigger'); add_unique('tool')
    return seq[:15]

def _node_defaults(type_id: str) -> dict:
    label_map = {
        'trigger':'Trigger','requirement':'Requirement Intake','hld':'High-Level Design','lld':'Low-Level Design','coding':'Coding','junit':'JUnit Writer','qa':'QA Automation','review':'Feature Review','branching':'Branching','condition':'Condition','http':'HTTP','tool':'Tool','mcp_write':'MCP Write','mcp_read':'MCP Read','vector_upsert':'Vector Upsert','vector_query':'Vector Query','acp_send':'ACP Send','acp_recv':'ACP Receive'
    }
    emoji_map = {
        'trigger':'🟢','requirement':'📝','hld':'🧱','lld':'📐','coding':'💻','junit':'🧪','qa':'🤖','review':'🔎','branching':'🌿','condition':'⚖️','http':'🌐','tool':'🛠️','mcp_write':'🧬','mcp_read':'🧬','vector_upsert':'🧩','vector_query':'🧭','acp_send':'📤','acp_recv':'📥'
    }
    return dict(label=label_map.get(type_id, type_id.title()), type=label_map.get(type_id, type_id.title()), typeId=type_id, emoji=emoji_map.get(type_id,'⚙️'))

@app.post('/chat/flow_build', response_model=ChatBuildResponse)
async def chat_flow_build(req: ChatBuildRequest):
    user_msgs = [m for m in req.history if m.role == 'user']
    last_text = user_msgs[-1].content if user_msgs else ''
    seq = _heuristic_nodes_from_text(last_text)
    existing_ids = {n.id for n in req.current_flow.nodes}
    base_x = max([n.position.get('x',0) for n in req.current_flow.nodes] + [100]) + 260
    new_nodes: list[Node] = []
    for i, t in enumerate(seq):
        new_id = f"chat_{t}_{len(existing_ids)+i}"
        while new_id in existing_ids:
            new_id += 'x'
        existing_ids.add(new_id)
        nd = _node_defaults(t)
        node = Node(id=new_id, type='agent', position={'x': base_x + i*260, 'y': 120 + (i%4)*160}, data=NodeData(id=new_id, **nd))
        new_nodes.append(node)
    new_edges: list[Edge] = []
    for i in range(len(new_nodes)-1):
        e_id = f"chat_e_{i}_{new_nodes[i].id}_{new_nodes[i+1].id}"
        new_edges.append(Edge(id=e_id, source=new_nodes[i].id, target=new_nodes[i+1].id))
    diff = FlowDiff(add_nodes=new_nodes, add_edges=new_edges)
    explanation = f"Added {len(new_nodes)} nodes inferred from description keywords." if new_nodes else "No new nodes inferred."
    assistant_msg = ChatMessage(role='assistant', content=explanation)
    history_out = req.history + [assistant_msg]
    return ChatBuildResponse(messages=history_out, diff=diff, explanation=explanation)

# Runs: start, status, logs, cancel

@app.post("/runFlow")
async def run_flow_endpoint(req: RunRequest):
    global _flow_cache
    flow = req.flow.model_dump() if req.flow else (_flow_cache or load_flow_from_disk())
    if not flow:
        return JSONResponse({"error": "no flow provided or loaded"}, status_code=400)
    run_id = str(uuid.uuid4())
    run_cancels[run_id] = asyncio.Event()
    run_status[run_id] = RunStatus(runId=run_id, status='running', started=now_ms(), flowName=(flow.get('name') if isinstance(flow, dict) else None))
    run_logs[run_id] = []
    # persist run start
    db = get_runs_db()
    if db:
        db.create_run(run_id, status='running', started=run_status[run_id].started, flow_name=run_status[run_id].flowName)
    async def _run():
        try:
            await run_flow(run_id, flow, start_node_id=req.start_node_id, single_id=None, from_here=False, context=req.context, cancel=run_cancels[run_id], debug=req.debug or False, simulation=req.simulation or False)
            if run_status.get(run_id):
                run_status[run_id].status = 'completed'
                run_status[run_id].ended = now_ms()
            if db:
                db.update_run(run_id, status='completed', ended=run_status[run_id].ended)
        except asyncio.CancelledError:
            if run_status.get(run_id):
                run_status[run_id].status = 'cancelled'
                run_status[run_id].ended = now_ms()
            if db:
                db.update_run(run_id, status='cancelled', ended=run_status[run_id].ended)
        except Exception as e:
            if run_status.get(run_id):
                run_status[run_id].status = 'error'
                run_status[run_id].error = str(e)
                run_status[run_id].ended = now_ms()
            if db:
                db.update_run(run_id, status='error', error=str(e), ended=run_status[run_id].ended)
        finally:
            # cleanup cancel
            run_cancels.pop(run_id, None)
    # hook broadcaster to capture logs
    orig_send = broadcaster.send
    async def capturing_send(message: Dict[str, Any]):
        if message.get('type') == 'log' and message.get('runId') == run_id:
            buf = run_logs.get(run_id)
            if buf is not None:
                buf.append(message)
                if len(buf) > RUN_LOG_LIMIT:
                    del buf[0:len(buf)-RUN_LOG_LIMIT]
            # update last message
            if run_status.get(run_id):
                run_status[run_id].lastMessage = message.get('message')
            # persist log and last message
            if db:
                try:
                    db.append_log(message)
                    if message.get('message'):
                        db.update_run(run_id, last_message=message.get('message'))
                except Exception:
                    pass
        await orig_send(message)
    broadcaster.send = capturing_send
    run_tasks[run_id] = asyncio.create_task(_run())
    def _restore(_):
        broadcaster.send = orig_send
        run_tasks.pop(run_id, None)
    run_tasks[run_id].add_done_callback(_restore)
    return {"status": "started", "runId": run_id}

@app.post("/runAgent")
async def run_agent_endpoint(req: RunRequest):
    global _flow_cache
    flow = req.flow.model_dump() if req.flow else (_flow_cache or load_flow_from_disk())
    if not flow:
        return JSONResponse({"error": "no flow provided or loaded"}, status_code=400)
    if not req.single_id:
        return JSONResponse({"error": "single_id required"}, status_code=400)
    run_id = str(uuid.uuid4())
    run_cancels[run_id] = asyncio.Event()
    run_status[run_id] = RunStatus(runId=run_id, status='running', started=now_ms(), flowName=(flow.get('name') if isinstance(flow, dict) else None))
    run_logs[run_id] = []
    db = get_runs_db()
    if db:
        db.create_run(run_id, status='running', started=run_status[run_id].started, flow_name=run_status[run_id].flowName)
    async def _run():
        try:
            await run_flow(run_id, flow, start_node_id=None, single_id=req.single_id, from_here=req.from_here or False, context=req.context, cancel=run_cancels[run_id], debug=req.debug or False, simulation=req.simulation or False)
            if run_status.get(run_id):
                run_status[run_id].status = 'completed'
                run_status[run_id].ended = now_ms()
            if db:
                db.update_run(run_id, status='completed', ended=run_status[run_id].ended)
        except asyncio.CancelledError:
            if run_status.get(run_id):
                run_status[run_id].status = 'cancelled'
                run_status[run_id].ended = now_ms()
            if db:
                db.update_run(run_id, status='cancelled', ended=run_status[run_id].ended)
        except Exception as e:
            if run_status.get(run_id):
                run_status[run_id].status = 'error'
                run_status[run_id].error = str(e)
                run_status[run_id].ended = now_ms()
            if db:
                db.update_run(run_id, status='error', error=str(e), ended=run_status[run_id].ended)
        finally:
            run_cancels.pop(run_id, None)
    orig_send = broadcaster.send
    async def capturing_send(message: Dict[str, Any]):
        if message.get('type') == 'log' and message.get('runId') == run_id:
            buf = run_logs.get(run_id)
            if buf is not None:
                buf.append(message)
                if len(buf) > RUN_LOG_LIMIT:
                    del buf[0:len(buf)-RUN_LOG_LIMIT]
            if run_status.get(run_id):
                run_status[run_id].lastMessage = message.get('message')
            if db:
                try:
                    db.append_log(message)
                    if message.get('message'):
                        db.update_run(run_id, last_message=message.get('message'))
                except Exception:
                    pass
        await orig_send(message)
    broadcaster.send = capturing_send
    run_tasks[run_id] = asyncio.create_task(_run())
    def _restore(_):
        broadcaster.send = orig_send
        run_tasks.pop(run_id, None)
    run_tasks[run_id].add_done_callback(_restore)
    return {"status": "started", "runId": run_id}

@app.get('/runs')
async def runs_list():
    db = get_runs_db()
    if db:
        return db.list_runs()
    return [v.model_dump() for v in run_status.values()]

@app.get('/runs/{run_id}')
async def runs_get(run_id: str):
    db = get_runs_db()
    if db:
        st = db.get_run(run_id)
        if not st:
            return JSONResponse({'error':'not found'}, status_code=404)
        return st
    st = run_status.get(run_id)
    if not st:
        return JSONResponse({'error':'not found'}, status_code=404)
    return st.model_dump()

@app.get('/runs/{run_id}/logs')
async def runs_logs_api(run_id: str, offset: int = Query(0, ge=0), limit: Optional[int] = Query(None, ge=1)):
    db = get_runs_db()
    if db:
        logs, total = db.get_logs(run_id, offset=offset, limit=limit)
        if total == 0 and run_logs.get(run_id) is None:
            return JSONResponse({'error':'not found'}, status_code=404)
        return {'logs': logs, 'total': total}
    buf = run_logs.get(run_id)
    if buf is None:
        return JSONResponse({'error':'not found'}, status_code=404)
    return {'logs': buf[offset:], 'total': len(buf)}

@app.websocket("/ws/logs")
async def ws_logs(ws: WebSocket):
    await ws.accept()
    broadcaster.add(ws)
    try:
        while True:
            try:
                await asyncio.wait_for(ws.receive_text(), timeout=30.0)
            except asyncio.TimeoutError:
                # keepalive: send a ping message (optional)
                await ws.send_text(json.dumps({"type":"ping","time": now_ms()}))
    except WebSocketDisconnect:
        broadcaster.discard(ws)
    except Exception:
        broadcaster.discard(ws)

@app.post("/stop/{run_id}")
async def stop_run(run_id: str):
    ev = run_cancels.get(run_id)
    if not ev:
        return JSONResponse({"error":"runId not found"}, status_code=404)
    ev.set()
    return {"status":"cancelling","runId":run_id}

from mcp_acp_vector import mcp_store, acp_bus, vector_db, InMemoryVectorDB, ChromaVectorDB

@app.get("/mcp/{sid}")
async def mcp_get(sid: str):
    return mcp_store.get(sid)

@app.post("/mcp/{sid}/persona")
async def mcp_set_persona(sid: str, body: dict):
    mcp_store.set_persona(sid, body or {})
    return {"status":"ok"}

@app.post("/mcp/{sid}/memory/{key}")
async def mcp_set_memory(sid: str, key: str, body: dict):
    mcp_store.set_memory(sid, key, body)
    return {"status":"ok"}

@app.post("/mcp/{sid}/vars/{key}")
async def mcp_set_var(sid: str, key: str, body: dict):
    mcp_store.set_var(sid, key, body)
    return {"status":"ok"}

@app.post("/acp/register/{agent_id}")
async def acp_register(agent_id: str, req: ACPRegisterRequest):
    acp_bus.register(agent_id, req.meta or {})
    return {"status":"ok"}

@app.post("/acp/send/{to_agent}")
async def acp_send(to_agent: str, req: ACPSendRequest):
    acp_bus.send(to_agent, {"from":"api", "time": now_ms(), "payload": req.payload})
    return {"status":"ok"}

@app.get("/acp/inbox/{agent_id}")
async def acp_inbox(agent_id: str, max_n: int = 10):
    return {"messages": acp_bus.receive(agent_id, max_n)}

@app.post("/vectors/upsert")
async def vectors_upsert(req: VectorsUpsertRequest):
    _id = req.id or f"item-{now_ms()}"
    vector_db.upsert(_id, text=req.text, vector=req.vector, payload=req.payload)
    return {"status":"ok","id":_id}

@app.post("/vectors/query")
async def vectors_query(req: VectorsQueryRequest):
    res = vector_db.query(text=req.text, vector=req.vector, top_k=int(req.topK))
    return {"results":[{"id":_id,"score":s,"payload":p} for _id,s,p in res]}

@app.get("/vectors/health")
async def vectors_health():
    info: Dict[str, Any] = {"ok": False}
    try:
        # Detect backend type and gather diagnostics
        if isinstance(vector_db, InMemoryVectorDB):
            count = len(getattr(vector_db, "items", {}))
            info.update({
                "ok": True,
                "backend": "memory",
                "dim": getattr(vector_db, "dim", None),
                "count": count,
            })
        elif isinstance(vector_db, ChromaVectorDB):
            # Try a lightweight call to ensure the store is reachable
            try:
                count = int(vector_db.collection.count())
                ok = True
            except Exception as e:
                count = None
                ok = False
                info["error"] = str(e)
            info.update({
                "ok": ok,
                "backend": "chroma",
                "dim": getattr(vector_db, "dim", None),
                "count": count,
                "chroma": {
                    "path": os.environ.get("CROW_CHROMA_PATH", "./chroma"),
                    "collection": os.environ.get("CROW_CHROMA_COLLECTION", "crow"),
                },
            })
        else:
            info.update({
                "ok": True,
                "backend": "unknown",
            })
    except Exception as e:
        info["ok"] = False
        info["error"] = str(e)
    return info
