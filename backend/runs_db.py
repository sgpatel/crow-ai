import os
import sqlite3
import json
from threading import RLock
from typing import Any, Dict, List, Optional, Tuple


class RunsDB:
    def __init__(self, db_path: str):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self._lock = RLock()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with self._lock, self._connect() as con:
            cur = con.cursor()
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS runs (
                    run_id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    started INTEGER NOT NULL,
                    ended INTEGER,
                    flow_name TEXT,
                    error TEXT,
                    last_message TEXT
                )
                """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS run_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    time INTEGER NOT NULL,
                    agent_name TEXT,
                    flow_name TEXT,
                    message TEXT,
                    status TEXT,
                    node_id TEXT,
                    type_id TEXT,
                    duration_ms INTEGER,
                    details TEXT
                )
                """
            )
            cur.execute(
                "CREATE INDEX IF NOT EXISTS idx_run_logs_run_id ON run_logs(run_id, id)"
            )
            con.commit()

    # Run lifecycle
    def create_run(self, run_id: str, status: str, started: int, flow_name: Optional[str]):
        with self._lock, self._connect() as con:
            con.execute(
                "INSERT OR REPLACE INTO runs(run_id, status, started, ended, flow_name, error, last_message) VALUES (?,?,?,?,?,?,?)",
                (run_id, status, started, None, flow_name, None, None),
            )
            con.commit()

    def update_run(self, run_id: str, status: Optional[str] = None, ended: Optional[int] = None, error: Optional[str] = None, last_message: Optional[str] = None):
        sets: List[str] = []
        vals: List[Any] = []
        if status is not None:
            sets.append("status = ?"); vals.append(status)
        if ended is not None:
            sets.append("ended = ?"); vals.append(ended)
        if error is not None:
            sets.append("error = ?"); vals.append(error)
        if last_message is not None:
            sets.append("last_message = ?"); vals.append(last_message)
        if not sets:
            return
        sql = "UPDATE runs SET " + ", ".join(sets) + " WHERE run_id = ?"
        vals.append(run_id)
        with self._lock, self._connect() as con:
            con.execute(sql, tuple(vals))
            con.commit()

    # Logs
    def append_log(self, message: Dict[str, Any]):
        # message is the payload sent by broadcaster.send in flow_engine.log
        with self._lock, self._connect() as con:
            con.execute(
                """
                INSERT INTO run_logs(run_id, time, agent_name, flow_name, message, status, node_id, type_id, duration_ms, details)
                VALUES (?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    message.get("runId"),
                    int(message.get("time") or 0),
                    message.get("agentName"),
                    message.get("flowName"),
                    message.get("message"),
                    message.get("status"),
                    message.get("nodeId"),
                    message.get("typeId"),
                    int(message.get("durationMs") or 0) if message.get("durationMs") is not None else None,
                    message.get("details") if isinstance(message.get("details"), str) else (json.dumps(message.get("details")) if message.get("details") is not None else None),
                ),
            )
            con.commit()

    # Queries
    def list_runs(self) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as con:
            rows = con.execute(
                "SELECT run_id, status, started, ended, flow_name, error, last_message FROM runs ORDER BY started DESC"
            ).fetchall()
            return [
                dict(
                    runId=r["run_id"],
                    status=r["status"],
                    started=r["started"],
                    ended=r["ended"],
                    flowName=r["flow_name"],
                    error=r["error"],
                    lastMessage=r["last_message"],
                )
                for r in rows
            ]

    def get_run(self, run_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as con:
            r = con.execute(
                "SELECT run_id, status, started, ended, flow_name, error, last_message FROM runs WHERE run_id = ?",
                (run_id,),
            ).fetchone()
            if not r:
                return None
            return dict(
                runId=r["run_id"],
                status=r["status"],
                started=r["started"],
                ended=r["ended"],
                flowName=r["flow_name"],
                error=r["error"],
                lastMessage=r["last_message"],
            )

    def get_logs(self, run_id: str, offset: int = 0, limit: Optional[int] = None) -> Tuple[List[Dict[str, Any]], int]:
        with self._lock, self._connect() as con:
            total = con.execute("SELECT COUNT(1) AS c FROM run_logs WHERE run_id = ?", (run_id,)).fetchone()[0]
            sql = "SELECT id, run_id, time, agent_name, flow_name, message, status, node_id, type_id, duration_ms, details FROM run_logs WHERE run_id = ? ORDER BY id ASC"
            params: List[Any] = [run_id]
            if offset:
                sql += " LIMIT -1 OFFSET ?"
                params.append(offset)
            if limit is not None:
                # If both offset and limit are provided, we want LIMIT ? OFFSET ?
                # Adjust SQL accordingly
                if offset:
                    sql = "SELECT id, run_id, time, agent_name, flow_name, message, status, node_id, type_id, duration_ms, details FROM run_logs WHERE run_id = ? ORDER BY id ASC LIMIT ? OFFSET ?"
                    params = [run_id, limit, offset]
                else:
                    sql += " LIMIT ?"
                    params.append(limit)
            rows = con.execute(sql, tuple(params)).fetchall()
            logs = [
                dict(
                    type="log",
                    runId=r["run_id"],
                    time=r["time"],
                    agentName=r["agent_name"],
                    flowName=r["flow_name"],
                    message=r["message"],
                    status=r["status"],
                    nodeId=r["node_id"],
                    typeId=r["type_id"],
                    durationMs=r["duration_ms"],
                    details=r["details"],
                )
                for r in rows
            ]
            return logs, int(total)


_db_instance: Optional[RunsDB] = None


def init_runs_db(path: str) -> RunsDB:
    global _db_instance
    _db_instance = RunsDB(path)
    return _db_instance


def get_runs_db() -> Optional[RunsDB]:
    return _db_instance
