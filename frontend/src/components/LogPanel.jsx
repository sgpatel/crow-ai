import React, { useMemo, useState } from 'react'
import useFlowStore from '../store/flowStore'
import { format } from 'date-fns'

export default function LogPanel() {
  const logs = useFlowStore(s => s.logs)
  const [expanded, setExpanded] = useState({})
  const [filter, setFilter] = useState({ agent: '', level: 'all' })

  const filtered = useMemo(()=> logs.filter(l => {
    if (filter.agent && !l.agentName.toLowerCase().includes(filter.agent.toLowerCase())) return false
    if (filter.level !== 'all' && l.status !== filter.level) return false
    return true
  }), [logs, filter])

  return (
    <div className="logs">
      <div className="toolbar" style={{position:'sticky', top:0}}>
        <div className="section-title" style={{margin:0}}>Execution Logs</div>
        <div className="spacer" />
        <input placeholder="Filter by agent..." value={filter.agent} onChange={e=>setFilter(f=>({...f, agent: e.target.value}))}
          style={{background:'#0c1024', border:'1px solid #2a3160', color:'white', borderRadius:8, padding:'6px 8px'}} />
        <select value={filter.level} onChange={e=>setFilter(f=>({...f, level: e.target.value}))}>
          <option value="all">All</option>
          <option value="ok">ok</option>
          <option value="err">err</option>
          <option value="info">info</option>
        </select>
      </div>
      <div>
        <div className="log-row" style={{opacity:.7, fontWeight:700}}>
          <div>Timestamp</div>
          <div>Agent</div>
          <div>Flow</div>
          <div>Message</div>
          <div>Status</div>
        </div>
        {filtered.map((l, idx) => (
          <div key={l.id || idx}>
            <div className="log-row" onClick={()=>setExpanded(e=>({...e, [idx]: !e[idx]}))} style={{cursor:'pointer'}}>
              <div>{format(new Date(l.time || Date.now()), 'yyyy-MM-dd HH:mm:ss')}</div>
              <div>{l.agentName}</div>
              <div>{l.flowName}</div>
              <div className="msg">{l.message}</div>
              <div className={`status ${l.status}`}>{l.status}</div>
            </div>
            {expanded[idx] && l.details && (
              <div className="log-details">
                <pre style={{margin:0, whiteSpace:'pre-wrap'}}>{l.details}</pre>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}