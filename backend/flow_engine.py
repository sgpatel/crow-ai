import asyncio, random, httpx, json
import os, io, shlex, subprocess, sys, tempfile, textwrap
from typing import Dict, Any, List, Optional, Tuple, Set
from utils import async_sleep_ms, now_ms, jdump
from mcp_acp_vector import mcp_store, acp_bus, vector_db
from llm_client import LLMClient
from llm_logger import log_llm_request, log_llm_response, log_llm_exception, get_current_log_file


LATENCIES = {
    "trigger": (100, 300),
    "requirement": (500, 900),
    "hld": (500, 900),
    "lld": (500, 900),
    "coding": (900, 1500),
    "junit": (700, 1200),
    "qa": (1000, 1500),
    "review": (300, 700),
    "branching": (100, 200),
    "condition": (100, 200),
    "http": (400, 900),
    "tool": (300, 700),
    "default": (400, 800),
}

class Broadcaster:
    def __init__(self):
        self._clients: Set = set()

    def add(self, ws):
        self._clients.add(ws)

    def discard(self, ws):
        self._clients.discard(ws)

    async def send(self, message: Dict[str, Any]):
        dead = []
        text = json.dumps(message, ensure_ascii=False)
        for ws in list(self._clients):
            try:
                await ws.send_text(text)
            except Exception:
                dead.append(ws)
        for d in dead:
            self.discard(d)

broadcaster = Broadcaster()

def pick_latency(type_id: str) -> int:
    a,b = LATENCIES.get(type_id, LATENCIES["default"])
    return random.randint(a,b)

def index_graph(nodes: list[Dict[str, Any]], edges: list[Dict[str, Any]]):
    node_by_id = {n["id"]: n for n in nodes}
    outgoing = {n["id"]: [] for n in nodes}
    incoming_targets = set()
    for e in edges:
        outgoing.setdefault(e["source"], []).append(e)
        incoming_targets.add(e["target"])
    start_nodes = [n for n in nodes if n["id"] not in incoming_targets]
    return node_by_id, outgoing, start_nodes

async def log(run_id: str, agent: str, flow: str, message: str, status: str="info", details: Any=None, node_id: Optional[str]=None, type_id: Optional[str]=None, duration_ms: Optional[int]=None):
    payload = {
        "type": "log",
        "runId": run_id,
        "time": now_ms(),
        "agentName": agent,
        "flowName": flow,
        "message": message,
        "status": status,
        "nodeId": node_id,
        "typeId": type_id,
        "durationMs": duration_ms,
        "details": details if isinstance(details, str) else (jdump(details) if details is not None else None)
    }
    await broadcaster.send(payload)

# Very small safe evaluator supporting ctx['a'], ctx.a, literals and simple ops
ALLOWED_NAMES = {"True": True, "False": False, "None": None}
ALLOWED_OPS = {"==", "!=", ">", "<", ">=", "<=", "and", "or", "not"}

def eval_condition(expr: str, context: Dict[str, Any]) -> Any:
    try:
        # deny dangerous tokens
        forbidden = ["__", "import", "exec", "eval", "open", "os.", "sys.", "subprocess", "class", "lambda"]
        if any(tok in expr for tok in forbidden):
            return False
        # replace dotted ctx access with dict lookups roughly
        safe_expr = expr.replace("ctx.", "ctx.get(\"")
        # Not robust parse; keep minimal support; fall back to False on exceptions
        return eval(expr, {"__builtins__": {}}, {"ctx": context, **ALLOWED_NAMES})
    except Exception:
        return False

async def run_http(config: Dict[str, Any], context: Dict[str, Any], simulation: bool=False) -> Dict[str, Any]:
    method = (config.get("method") or "GET").upper()
    url = config.get("url") or "https://httpbin.org/get"
    headers_raw = config.get("headers") or {}
    if isinstance(headers_raw, str):
        try:
            headers = json.loads(headers_raw)
        except Exception:
            headers = {}
    else:
        headers = headers_raw
    data = config.get("body") or None
    timeout = config.get("timeout", 10)
    if simulation:
        return {"simulated": True, "method": method, "url": url}
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
        if method in ("GET","DELETE"):
            resp = await client.request(method, url, headers=headers, params=context.get("params") or {})
        else:
            body = data
            try:
                if isinstance(data, str):
                    body = data.format(**context)
            except Exception:
                pass
            resp = await client.request(method, url, headers=headers, json=context.get("json") or None, data=body)
        return {"status_code": resp.status_code, "headers": dict(resp.headers), "text": resp.text[:500]}

async def run_tool(config: Dict[str, Any], context: Dict[str, Any], debug: bool=False, simulation: bool=False) -> Dict[str, Any]:
    """Execute a tool based on config with safer python mode.
    Modes: echo|shell|python
    """
    mode = (config.get("mode") or "echo").lower()
    timeout = float(config.get("timeout", 10))
    if simulation:
        return {"simulated": True, "mode": mode}
    if mode == "echo":
        return {"mode": "echo", "payload": config.get("payload")}
    if mode == "shell":
        cmd = config.get("command") or "echo"
        raw_args = config.get("args") or []
        if isinstance(raw_args, str):
            if "," in raw_args:
                args_list = [a.strip() for a in raw_args.split(",") if a.strip()]
            else:
                args_list = shlex.split(raw_args)
        else:
            args_list = [str(a) for a in raw_args]
        argv = [cmd] + args_list
        if len(" ".join(argv)) > 400:
            return {"mode": "shell", "error": "command too long"}
        env_cfg = config.get("env") or {}
        if isinstance(env_cfg, str):
            try:
                env_cfg = json.loads(env_cfg)
            except Exception:
                env_cfg = {}
        env = {k: str(v) for k,v in env_cfg.items() if isinstance(k,str)}
        merged_env = os.environ.copy(); merged_env.update(env)
        cwd = config.get("cwd") or None
        stdin_data = config.get("stdin")
        try:
            proc = await asyncio.create_subprocess_exec(*argv, cwd=cwd, env=merged_env, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, stdin=asyncio.subprocess.PIPE if stdin_data else None)
            try:
                out, err = await asyncio.wait_for(proc.communicate(input=stdin_data.encode() if stdin_data else None), timeout=timeout)
            except asyncio.TimeoutError:
                proc.kill()
                return {"mode": "shell", "argv": argv, "timeout": True}
            return {"mode": "shell", "argv": argv, "code": proc.returncode, "stdout": out.decode(errors='ignore')[:2000], "stderr": err.decode(errors='ignore')[:1000]}
        except FileNotFoundError:
            return {"mode": "shell", "error": "command not found", "command": cmd}
        except Exception as e:
            return {"mode": "shell", "error": str(e)}
    if mode == "python":
        code = config.get("code") or config.get("script") or "result = 'no code'"
        # run minimal python code in a separate process with -I (isolated)
        py_code = textwrap.dedent(f"""
        import json
        context = json.loads(r'''{json.dumps(context)}''')
        result = None
        try:
        {textwrap.indent(code, '    ')}
        except Exception as _e:
            print('ERROR:', _e)
        print("__RESULT__::" + json.dumps(result))
        """)
        try:
            with tempfile.NamedTemporaryFile("w", delete=False, suffix=".py") as f:
                f.write(py_code)
                temp_path = f.name
            proc = await asyncio.create_subprocess_exec(sys.executable, "-I", temp_path, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
            try:
                out, err = await asyncio.wait_for(proc.communicate(), timeout=timeout)
            except asyncio.TimeoutError:
                proc.kill()
                return {"mode":"python","timeout":True}
            finally:
                try: os.remove(temp_path)
                except Exception: pass
            out_s = out.decode(errors='ignore')
            res_val = None
            if "__RESULT__::" in out_s:
                try:
                    res_val = json.loads(out_s.split("__RESULT__::",1)[1].strip())
                except Exception:
                    res_val = None
            return {"mode":"python","result": res_val, "stdout": out_s[:2000], "stderr": err.decode(errors='ignore')[:1000]}
        except Exception as e:
            return {"mode":"python","error": str(e)}
    return {"mode": mode, "error": "unsupported mode"}

async def run_node(run_id: str, node: Dict[str, Any], context: Dict[str, Any], debug: bool=False, simulation: bool=False) -> Dict[str, Any]:
    data = node.get("data", {})
    type_id = data.get("typeId") or "default"
    label = data.get("label") or type_id
    flow_name = data.get("flowName") or "default"
    cfg = data.get("config") or {}

    start_t = now_ms()
    await log(run_id, label, flow_name, "Started", "info", {"input": context if debug else list(context.keys())}, node_id=node.get("id"), type_id=type_id)
    await async_sleep_ms(pick_latency(type_id))

    output: Dict[str, Any] = {"nodeId": node["id"], "label": label, "typeId": type_id}

    if type_id in ("trigger","requirement","hld","lld","coding","junit","qa","review","default"):
        if type_id == "coding":
            output["artifacts"] = ["src/service/UserService.java", "src/controller/UserController.java"]
        if type_id == "junit":
            output["tests"] = ["UserServiceTest", "UserControllerTest"]
        if type_id == "qa":
            output["qa"] = {"passed": 42, "failed": 2, "coverage": "86%"}
        output["summary"] = f"{label} completed"

    elif type_id == "http":
        http_res = await run_http(cfg, context, simulation=simulation)
        output["http"] = http_res
        output["summary"] = f"HTTP {cfg.get('method','GET')} {cfg.get('url','')} ⇒ {http_res.get('status_code','sim')}"

    elif type_id == "tool":
        tool_res = await run_tool(cfg, context, debug=debug, simulation=simulation)
        output["tool"] = tool_res
        if tool_res.get("error"):
            output["summary"] = f"Tool error: {tool_res.get('error')}"
        elif tool_res.get("timeout"):
            output["summary"] = "Tool timeout"
        else:
            mode = tool_res.get("mode")
            output["summary"] = f"Tool {mode} executed"

    elif type_id == "mcp_write":
        sid = cfg.get("sessionId") or "default"
        key = cfg.get("key") or "var"
        value = cfg.get("value") or context
        mcp_store.set_var(sid, key, value)
        output["mcp"] = {"sessionId": sid, "key": key, "value": value if debug else "(hidden)"}
        output["summary"] = f"MCP write {key}"

    elif type_id == "mcp_read":
        sid = cfg.get("sessionId") or "default"
        key = cfg.get("key")
        session = mcp_store.get(sid)
        val = session.get("vars", {}).get(key) if key else session
        output["mcp"] = {"sessionId": sid, "key": key, "value": val if debug else "(hidden)"}
        output["summary"] = f"MCP read {key or 'session'}"

    elif type_id == "acp_send":
        to_agent = cfg.get("to") or "reviewer"
        msg = {"from": label, "time": now_ms(), "payload": context if debug else list(context.keys())}
        acp_bus.send(to_agent, msg)
        output["acp"] = {"to": to_agent, "sent": True}
        output["summary"] = f"ACP send to {to_agent}"

    elif type_id == "acp_recv":
        agent_id = cfg.get("agentId") or "reviewer"
        msgs = acp_bus.receive(agent_id, max_n=int(cfg.get('max', 10)))
        output["acp"] = {"agentId": agent_id, "messages": msgs if debug else f"{len(msgs)} msgs"}
        output["summary"] = f"ACP recv {len(msgs)}"

    elif type_id == "vector_upsert":
        _id = cfg.get("id") or f"item-{now_ms()}"
        text = cfg.get("text")
        vector = cfg.get("vector")
        vector_db.upsert(_id, text=text, vector=vector, payload={"node": label})
        output["vector"] = {"upserted": _id}
        output["summary"] = f"Vector upsert {_id}"

    elif type_id == "vector_query":
        text = cfg.get("text")
        vector = cfg.get("vector")
        k = int(cfg.get("topK", 5))
        hits = vector_db.query(text=text, vector=vector, top_k=k)
        output["results"] = [{"id": _id, "score": score, "payload": payload} for _id, score, payload in hits]
        output["summary"] = f"Vector query top {k}"
        if hits:
            context["selected"] = hits[0][0]
            context["input"] = hits[0][0]

    elif type_id == "llm":
        # Config: provider, model, system, prompt, temperature
        provider = (cfg.get("provider") or os.environ.get('CROW_LLM_PROVIDER') or 'openai').lower()
        model = cfg.get("model") or os.environ.get('CROW_LLM_MODEL') or ('gpt-4o-mini' if provider=='openai' else 'llama3.1')
        system = cfg.get("system") or "You are a helpful assistant."
        # allow simple templating with context
        prompt = cfg.get("prompt") or ""
        try:
            user = str(prompt).format(**context)
        except Exception:
            user = str(prompt)
        temp = float(cfg.get("temperature", 0.2))
        
        # Debug logging for LLM execution
        node_id = node.get("id", "unknown")
        await log(run_id, label, flow_name, f"LLM request: provider={provider}, model={model}", "info", node_id=node_id, type_id=type_id)
        log_llm_request(node_id, provider, model, system, user, temp)
        
        start_llm_time = now_ms()
        try:
            client = LLMClient(provider=provider,
                               base_url=cfg.get("baseUrl") or os.environ.get('CROW_LLM_BASE_URL'),
                               api_key=os.environ.get('CROW_LLM_API_KEY') or os.environ.get('OPENAI_API_KEY'),
                               timeout=float(cfg.get('timeout', 90)))  # Increased to 90 seconds
            res = await client.chat(model=model, system=system, user=user, temperature=temp)
            llm_duration = now_ms() - start_llm_time
            await log(run_id, label, flow_name, f"LLM response received ({llm_duration}ms)", "info", node_id=node_id, type_id=type_id)
            log_llm_response(node_id, res, llm_duration)
        except Exception as e:
            llm_duration = now_ms() - start_llm_time
            await log(run_id, label, flow_name, f"LLM exception: {str(e)}", "error", node_id=node_id, type_id=type_id)
            log_llm_exception(node_id, e, llm_duration)
            res = {"error": f"LLM exception: {str(e)}"}
            
        output["llm"] = res
        content = res.get("content") if isinstance(res, dict) else None
        if content:
            context["input"] = content
        
        # Log current log file for user
        log_file_path = get_current_log_file()
        await log(run_id, label, flow_name, f"Detailed logs: {log_file_path}", "info", node_id=node_id, type_id=type_id)
        
        output["summary"] = "LLM responded" if content else (f"LLM error: {res.get('error')}" if isinstance(res, dict) and res.get('error') else "LLM called")

    elif type_id in ("branching","condition"):
        output["summary"] = f"{label} evaluated"

    else:
        output["summary"] = f"{label} processed"

    dur = now_ms() - start_t
    await log(run_id, label, flow_name, output["summary"], "ok", output, node_id=node.get("id"), type_id=type_id, duration_ms=dur)
    return output

async def run_flow(run_id: str, flow: Dict[str, Any], start_node_id: Optional[str]=None, single_id: Optional[str]=None, from_here: bool=False, context: Optional[Dict[str, Any]]=None, cancel=None, debug: bool=False, simulation: bool=False):
    context = context or {}
    nodes = [dict(n) for n in flow.get("nodes", [])]
    edges = [dict(e) for e in flow.get("edges", [])]
    node_by_id, outgoing, start_nodes = index_graph(nodes, edges)

    # single node run
    if single_id and not from_here:
        node = node_by_id.get(single_id)
        if not node:
            await log(run_id, "System", "default", f"Node {single_id} not found", "err")
            return
        await log(run_id, "System", "default", "Run started", "info")
        await run_node(run_id, node, dict(context), debug=debug, simulation=simulation)
        await log(run_id, "System", "default", "Run complete", "ok")
        return

    # resolve start
    frontier: list[dict] = []
    if start_node_id:
        frontier = [{"id": start_node_id}]
    elif single_id and from_here:
        frontier = [{"id": single_id}]
    else:
        frontier = ([{"id": start_nodes[0]["id"]}] if start_nodes else [])

    if not frontier:
        await log(run_id, "System", "default", "No start node found", "err")
        return

    await log(run_id, "System", "default", "Run started", "info")

    # BFS-like traversal
    while frontier:
        if cancel and cancel.is_set():
            await log(run_id, 'System', 'default', 'Flow cancelled', 'warn')
            return
        curr = frontier.pop(0)
        node = node_by_id.get(curr["id"])
        if not node:
            continue
        out = await run_node(run_id, node, context, debug=debug, simulation=simulation)
        key = node.get("data", {}).get("typeId") or "node"
        context[key] = out
        outs = outgoing.get(curr["id"], [])
        next_ids: list[str] = []
        if node.get("data", {}).get("typeId") in ("branching","condition"):
            expr = node.get("data", {}).get("config", {}).get("expr") or node.get("data", {}).get("config", {}).get("condition")
            result = False
            if expr:
                result = bool(eval_condition(expr, context))
            path_key = "true" if result else "false"
            for e in outs:
                label = (e.get("label") or e.get("data", {}).get("path") or "").lower()
                if label == path_key:
                    next_ids.append(e["target"])
            if not next_ids:
                next_ids = [e["target"] for e in outs]
        else:
            next_ids = [e["target"] for e in outs]
        for nid in next_ids:
            frontier.append({"id": nid})
    await log(run_id, "System", "default", "Flow completed", "ok")