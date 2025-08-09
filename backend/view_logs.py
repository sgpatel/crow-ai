#!/usr/bin/env python3
import sqlite3
import json
from datetime import datetime

def view_logs(db_path="data/runs.db", limit=50):
    """View recent logs from the runs database"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Get recent logs
    cursor.execute("""
        SELECT run_id, agent_name, flow_name, message, status, details, 
               node_id, type_id, duration_ms, time 
        FROM run_logs 
        ORDER BY time DESC 
        LIMIT ?
    """, (limit,))
    
    logs = cursor.fetchall()
    
    print(f"\n=== RECENT LOGS (Last {len(logs)} entries) ===\n")
    
    for log in logs:
        run_id, agent_name, flow_name, message, status, details, node_id, type_id, duration_ms, time = log
        
        # Convert timestamp
        timestamp = datetime.fromtimestamp(time / 1000).strftime("%Y-%m-%d %H:%M:%S")
        
        print(f"[{timestamp}] {status.upper()}")
        print(f"  Run: {run_id}")
        print(f"  Agent: {agent_name} ({type_id}) - Flow: {flow_name}")
        print(f"  Message: {message}")
        if node_id:
            print(f"  Node: {node_id}")
        if duration_ms:
            print(f"  Duration: {duration_ms}ms")
        if details and len(details) > 2:  # Not just "{}"
            try:
                detail_obj = json.loads(details)
                if isinstance(detail_obj, dict):
                    # Show LLM responses if they exist
                    if 'llm' in detail_obj:
                        llm_data = detail_obj['llm']
                        print(f"  LLM Response:")
                        if 'content' in llm_data:
                            content = llm_data['content']
                            # Truncate very long content
                            if len(content) > 500:
                                print(f"    {content[:500]}...")
                            else:
                                print(f"    {content}")
                        if 'error' in llm_data:
                            print(f"    ERROR: {llm_data['error']}")
                    # Show other details for debugging
                    elif detail_obj.get('input'):
                        input_data = detail_obj['input']
                        if isinstance(input_data, dict) and len(str(input_data)) > 200:
                            print(f"  Input: (large object, {len(input_data)} keys)")
                        else:
                            print(f"  Input: {input_data}")
            except json.JSONDecodeError:
                print(f"  Details: {details[:200]}...")
        print("-" * 60)
    
    conn.close()

def view_runs(db_path="data/runs.db"):
    """View all runs"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT run_id, flow_name, status, started, ended,
               (SELECT COUNT(*) FROM run_logs WHERE run_logs.run_id = runs.run_id) as log_count
        FROM runs 
        ORDER BY started DESC
    """)
    
    runs = cursor.fetchall()
    
    print(f"\n=== ALL RUNS ({len(runs)} total) ===\n")
    
    for run in runs:
        run_id, flow_name, status, started, ended, log_count = run
        
        created = datetime.fromtimestamp(started / 1000).strftime("%Y-%m-%d %H:%M:%S")
        updated = datetime.fromtimestamp(ended / 1000).strftime("%Y-%m-%d %H:%M:%S") if ended else "In Progress"
        
        print(f"Run ID: {run_id}")
        print(f"Flow: {flow_name}")
        print(f"Status: {status}")
        print(f"Created: {created}")
        print(f"Updated: {updated}")
        print(f"Logs: {log_count} entries")
        print("-" * 40)
    
    conn.close()

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "runs":
            view_runs()
        elif sys.argv[1] == "logs":
            limit = int(sys.argv[2]) if len(sys.argv) > 2 else 50
            view_logs(limit=limit)
    else:
        print("Usage:")
        print("  python view_logs.py runs        # View all runs")
        print("  python view_logs.py logs [N]    # View last N logs (default 50)")
        print()
        # Default: show recent logs
        view_logs(limit=20)
