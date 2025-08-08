# Agent Orchestrator Backend (FastAPI)

## Features
- WebSocket `/ws/logs` for real-time log streaming
- `POST /runFlow` to execute a flow
- `POST /runAgent` to execute a single node (optionally from here)
- `GET /flows/export` and `POST /flows/import` for flow JSON
- Advanced node types: trigger, requirement, hld, lld, coding, junit, qa, review, branching, condition, http, tool
- Async engine with simulated latencies per node type

## Run
```bash
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```