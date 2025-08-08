import React, { useState } from 'react'
import useFlowStore from '../store/flowStore'

export default function ContextInspector() {
  const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000'
  const [sid, setSid] = useState('demo')
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [writeKey, setWriteKey] = useState('')
  const [writeValue, setWriteValue] = useState('')

  const refresh = async () => {
    setLoading(true)
    try {
      const res = await fetch(`${API_BASE}/mcp/${sid}`)
      const j = await res.json()
      setData(j)
    } catch (e) {
      setData({ error: String(e) })
    } finally {
      setLoading(false)
    }
  }

  const writeVar = async () => {
    try {
      let val
      try { val = JSON.parse(writeValue) } catch { val = writeValue }
      await fetch(`${API_BASE}/mcp/${sid}/vars/${writeKey}`, { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(val) })
      await refresh()
      setWriteKey(''); setWriteValue('')
    } catch {}
  }

  return (
    <div className="props" style={{marginTop:16}}>
      <div className="section-title">Context Inspector (MCP)</div>
      <div className="row">
        <label>Session ID</label>
        <input value={sid} onChange={e=>setSid(e.target.value)} placeholder="demo" />
      </div>
      <button className="btn" onClick={refresh} disabled={loading}>{loading ? 'Loading...' : 'Refresh'}</button>
      <div className="row" style={{marginTop:8}}>
        <pre style={{whiteSpace:'pre-wrap'}}>{data ? JSON.stringify(data, null, 2) : 'No data loaded.'}</pre>
      </div>
      <div className="section-title">Write Variable</div>
      <div className="row"><label>Key</label><input value={writeKey} onChange={e=>setWriteKey(e.target.value)} placeholder="varName" /></div>
      <div className="row"><label>Value (JSON or text)</label><textarea rows={3} value={writeValue} onChange={e=>setWriteValue(e.target.value)} /></div>
      <button className="btn" onClick={writeVar} disabled={!writeKey}>Save</button>
      <div className="section-title">Tips</div>
      <div style={{fontSize:12, color:'#9ba3b4'}}>
        Use edge labels <code>top1</code>, <code>top2</code>, ... from a <b>Vector Query</b> node to pass that result to the next node via <code>context.selected</code> and <code>context.input</code>.<br/>
        Use <code>each</code>/<code>all</code>/<code>fanout</code> to fan out to the next node once per result.
      </div>
    </div>
  )
}