from fastapi import FastAPI, WebSocket, WebSocketDisconnect, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from typing import Dict, Any, Optional
import asyncio, json, os, uuid

from schemas import Flow, RunRequest, ImportRequest, SaveFlowRequest, RenameFlowRequest, DeleteFlowRequest, FlowMeta
from flow_engine import broadcaster, run_flow
from utils import now_ms

app = FastAPI(title="Agent Orchestrator Backend")


run_tasks = {}  # runId -> asyncio.Task
run_cancels = {}  # runId -> asyncio.Event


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
    load_flow_from_disk()

@app.get("/health")
async def health():
    return {"ok": True, "time": now_ms()}

@app.get('/flows')
async def flows_list():
    return { 'active': _current_flow_name, 'flows': [m.model_dump() for m in list_flows()] }

@app.get('/flows/{name}')
async def flows_get(name: str):
    p = flow_path(name)
    if not os.path.exists(p):
        return JSONResponse({'error':'not found'}, status_code=404)
    with open(p,'r',encoding='utf-8') as f:
        return json.load(f)

@app.post('/flows/save')
async def flows_save(req: SaveFlowRequest):
    global _current_flow_name
    flow = req.flow.model_dump()
    flow['name'] = flow.get('name') or 'unnamed'
    with open(flow_path(flow['name']), 'w', encoding='utf-8') as f:
        json.dump(flow, f, indent=2, ensure_ascii=False)
    _current_flow_name = flow['name']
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
    return {'status':'ok','name': req.new_name}

@app.post('/flows/delete')
async def flows_delete(req: DeleteFlowRequest):
    p = flow_path(req.name)
    if not os.path.exists(p):
        return JSONResponse({'error':'not found'}, status_code=404)
    os.remove(p)
    return {'status':'ok'}

@app.post('/flows/activate/{name}')
async def flows_activate(name: str):
    global _flow_cache, _current_flow_name
    p = flow_path(name)
    if not os.path.exists(p):
        return JSONResponse({'error':'not found'}, status_code=404)
    with open(p,'r',encoding='utf-8') as f:
        _flow_cache = json.load(f)
    _current_flow_name = name
    save_flow_to_disk(_flow_cache)
    return {'status':'ok','active': name}

# Adapt existing export/import to reference current active
@app.get("/flows/export")
async def export_flow():
    global _flow_cache
    if _flow_cache is None:
        load_flow_from_disk()
    if _flow_cache is None:
        return JSONResponse({"error": "no flow loaded"}, status_code=404)
    return _flow_cache

@app.post("/flows/import")
async def import_flow(req: ImportRequest):
    global _flow_cache, _current_flow_name
    _flow_cache = req.flow.model_dump()
    _current_flow_name = _flow_cache.get('name') or 'imported'
    save_flow_to_disk(_flow_cache)
    # also persist as named flow
    with open(flow_path(_current_flow_name), 'w', encoding='utf-8') as f:
        json.dump(_flow_cache, f, indent=2, ensure_ascii=False)
    return {"status": "ok", "name": _current_flow_name, "nodes": len(_flow_cache.get("nodes", [])), "edges": len(_flow_cache.get("edges", []))}

@app.post("/runFlow")
async def run_flow_endpoint(req: RunRequest):
    global _flow_cache
    flow = req.flow.model_dump() if req.flow else (_flow_cache or load_flow_from_disk())
    if not flow:
        return JSONResponse({"error": "no flow provided or loaded"}, status_code=400)
    run_id = str(uuid.uuid4())
    run_cancels[run_id] = asyncio.Event()
    run_tasks[run_id] = asyncio.create_task(run_flow(run_id, flow, start_node_id=req.start_node_id, single_id=None, from_here=False, context=req.context, cancel=run_cancels[run_id], debug=req.debug or False, simulation=req.simulation or False))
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
    run_tasks[run_id] = asyncio.create_task(run_flow(run_id, flow, start_node_id=None, single_id=req.single_id, from_here=req.from_here or False, context=req.context, cancel=run_cancels[run_id], debug=req.debug or False, simulation=req.simulation or False))
    return {"status": "started", "runId": run_id}

@app.websocket("/ws/logs")
async def ws_logs(ws: WebSocket):
    await ws.accept()
    broadcaster.add(ws)
    try:
        while True:
            # keep alive / receive filter messages if any
            await ws.receive_text()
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


from mcp_acp_vector import mcp_store, acp_bus, vector_db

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
async def acp_register(agent_id: str, meta: dict):
    acp_bus.register(agent_id, meta or {})
    return {"status":"ok"}

@app.post("/acp/send/{to_agent}")
async def acp_send(to_agent: str, body: dict):
    acp_bus.send(to_agent, {"from":"api", "time": now_ms(), "payload": body})
    return {"status":"ok"}

@app.get("/acp/inbox/{agent_id}")
async def acp_inbox(agent_id: str, max_n: int = 10):
    return {"messages": acp_bus.receive(agent_id, max_n)}

@app.post("/vectors/upsert")
async def vectors_upsert(body: dict):
    _id = body.get("id") or f"item-{now_ms()}"
    vector_db.upsert(_id, text=body.get("text"), vector=body.get("vector"), payload=body.get("payload"))
    return {"status":"ok","id":_id}

@app.post("/vectors/query")
async def vectors_query(body: dict):
    res = vector_db.query(text=body.get("text"), vector=body.get("vector"), top_k=int(body.get("topK", 5)))
    return {"results":[{"id":_id,"score":s,"payload":p} for _id,s,p in res]}
