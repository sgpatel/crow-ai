import React, { useState } from 'react'
import useFlowStore from '../store/flowStore'

export default function ChatBuilder() {
  const history = useFlowStore(s => s.chatHistory)
  const pendingDiff = useFlowStore(s => s.pendingDiff)
  const sendChat = useFlowStore(s => s.sendChat)
  const applyPendingDiff = useFlowStore(s => s.applyPendingDiff)
  const undoLastChange = useFlowStore(s => s.undoLastChange)
  const clearPendingDiff = useFlowStore(s => s.clearPendingDiff)
  const nodes = useFlowStore(s => s.nodes)
  const edges = useFlowStore(s => s.edges)
  const [input, setInput] = useState('')

  const newCount = pendingDiff ? (pendingDiff.add_nodes?.length || 0) : 0

  return (
    <div className="chat-builder">
      <div className="chat-header">🤖 Flow Chat Builder</div>
      <div className="chat-history">
        {history.map((m,i)=>(
          <div key={i} className={`msg ${m.role}`}>{m.content}</div>
        ))}
        {pendingDiff && (
          <div className="msg assistant pending">Proposed diff: +{pendingDiff.add_nodes?.length||0} nodes, +{pendingDiff.add_edges?.length||0} edges{pendingDiff.update_nodes?.length?`, ${pendingDiff.update_nodes.length} updates`:''}{pendingDiff.remove_node_ids?.length?`, -${pendingDiff.remove_node_ids.length} nodes`:''}{pendingDiff.remove_edge_ids?.length?`, -${pendingDiff.remove_edge_ids.length} edges`:''}</div>
        )}
      </div>
      <div className="chat-actions">
        <textarea rows={3} value={input} onChange={e=>setInput(e.target.value)} placeholder="Describe or refine the workflow..." />
        <div style={{display:'flex', gap:8}}>
          <button onClick={()=>{ sendChat(input); setInput('') }} disabled={!input.trim()}>Send</button>
          <button onClick={()=>applyPendingDiff()} disabled={!pendingDiff}>Apply Diff</button>
          <button onClick={()=>clearPendingDiff()} disabled={!pendingDiff}>Discard Diff</button>
          <button onClick={()=>undoLastChange()} disabled={!useFlowStore.getState().flowChangeStack.length}>Undo</button>
        </div>
        {pendingDiff && newCount>0 && (
          <div style={{fontSize:11, opacity:0.7}}>New nodes will appear at the right. Apply to merge into the flow.</div>
        )}
      </div>
    </div>
  )
}
