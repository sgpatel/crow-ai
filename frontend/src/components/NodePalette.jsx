import React from 'react'
import useFlowStore from '../store/flowStore'

const PALETTE = [
  { type: 'trigger', name: 'Trigger', desc: 'Start flow: manual/cron/webhook', emoji: '🟢' },
  { type: 'requirement', name: 'Requirement Intake', desc: 'Collect & normalize requirements', emoji: '📝' },
  { type: 'hld', name: 'High-Level Design', desc: 'Create architecture outline', emoji: '🧱' },
  { type: 'lld', name: 'Low-Level Design', desc: 'Detail components & contracts', emoji: '📐' },
  { type: 'coding', name: 'Coding', desc: 'Generate code artifacts', emoji: '💻' },
  { type: 'junit', name: 'JUnit Writer', desc: 'Generate unit tests', emoji: '🧪' },
  { type: 'qa', name: 'QA Automation', desc: 'E2E tests & reports', emoji: '🤖' },
  { type: 'review', name: 'Feature Review', desc: 'Summarize & validate', emoji: '🔎' },
  { type: 'branching', name: 'Branching', desc: 'Split flow into multiple paths', emoji: '🌿' },
  { type: 'condition', name: 'Condition', desc: 'If/else routing based on expr', emoji: '⚖️' },
  { type: 'http', name: 'HTTP', desc: 'Call HTTP API', emoji: '🌐' },
  { type: 'tool', name: 'Tool', desc: 'Run external tool', emoji: '🛠️' },
  { type: 'mcp_write', name: 'MCP Write', desc: 'Write to context', emoji: '🧬' },
  { type: 'mcp_read', name: 'MCP Read', desc: 'Read from context', emoji: '🧬' },
  { type: 'vector_upsert', name: 'Vector Upsert', desc: 'Add to vector DB', emoji: '🧩' },
  { type: 'vector_query', name: 'Vector Query', desc: 'Search vector DB', emoji: '🧭' },
  { type: 'acp_send', name: 'ACP Send', desc: 'Send message to agent', emoji: '📤' },
  { type: 'acp_recv', name: 'ACP Receive', desc: 'Consume agent inbox', emoji: '📥' },
]

export default function NodePalette() {

  const setLastPalette = useFlowStore(s => s.setLastPalette)
  const onDragStart = (e, type) => {
    e.dataTransfer.setData('application/agent-type', type)
    e.dataTransfer.effectAllowed = 'move'
    setLastPalette(type)
  }

  const addNodeFromPalette = useFlowStore(s => s.addNodeFromPalette)

  return (
    <div className="palette">
      <div className="section-title">Agent Palette</div>
      {PALETTE.map(p => (
        <div key={p.type} className="item" draggable onDragStart={(e)=>onDragStart(e, p.type)} onClick={() => { setLastPalette(p.type); addNodeFromPalette(p) }} title="Drag or click to add">
          <div className="name">{p.emoji} {p.name}</div>
          <div className="desc">{p.desc}</div>
        </div>
      ))}
    </div>
  )
}