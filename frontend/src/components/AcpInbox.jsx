import React, { useEffect, useState } from 'react'
const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000'

export default function AcpInbox() {
  const [agentId, setAgentId] = useState('reviewer')
  const [messages, setMessages] = useState([])
  const [poll, setPoll] = useState(true)

  useEffect(() => {
    let timer
    const fetchInbox = async () => {
      try {
        const res = await fetch(`${API_BASE}/acp/inbox/${agentId}`)
        if (res.ok) {
          const j = await res.json()
          if (j.messages?.length) setMessages(m => [...j.messages, ...m])
        }
      } catch {}
      finally {
        if (poll) timer = setTimeout(fetchInbox, 3000)
      }
    }
    fetchInbox()
    return () => { if (timer) clearTimeout(timer) }
  }, [agentId, poll])

  return (
    <div className="props" style={{marginTop:16}}>
      <div style={{display:'flex', alignItems:'center'}}>
        <div className="section-title" style={{margin:0}}>ACP Inbox</div>
        <label style={{marginLeft:'auto', fontSize:12}}><input type="checkbox" checked={poll} onChange={e=>setPoll(e.target.checked)} /> Poll</label>
      </div>
      <div className="row"><label>Agent ID</label><input value={agentId} onChange={e=>setAgentId(e.target.value)} /></div>
      <div className="row" style={{maxHeight:200, overflow:'auto', background:'#0c1024', padding:8, borderRadius:8, border:'1px solid #2a3160'}}>
        {messages.length === 0 && <div style={{opacity:.6}}>No messages.</div>}
        {messages.map((m,i)=>(
          <div key={i} style={{borderBottom:'1px solid #1f2948', padding:'4px 0'}}>
            <div style={{fontSize:12, color:'#9ba3b4'}}>{new Date(m.time).toLocaleTimeString()} from {m.from}</div>
            <pre style={{margin:0, whiteSpace:'pre-wrap', fontSize:12}}>{JSON.stringify(m.payload, null, 2)}</pre>
          </div>
        ))}
      </div>
    </div>
  )
}
