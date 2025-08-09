import React, { useState, useEffect } from 'react'
import useFlowStore from '../store/flowStore'
import Icon from './Icon'

const GROUPS = [
  { title:'Core', items:[
    { type: 'trigger', name: 'Trigger', desc: 'Start flow: manual/cron/webhook' },
    { type: 'branching', name: 'Branching', desc: 'Split flow into multiple paths' },
    { type: 'condition', name: 'Condition', desc: 'If/else routing based on expr' },
  ]},
  { title:'Design & Build', items:[
    { type: 'requirement', name: 'Requirement Intake', desc: 'Collect & normalize requirements' },
    { type: 'hld', name: 'High-Level Design', desc: 'Create architecture outline' },
    { type: 'lld', name: 'Low-Level Design', desc: 'Detail components & contracts' },
    { type: 'coding', name: 'Coding', desc: 'Generate code artifacts' },
    { type: 'junit', name: 'JUnit Writer', desc: 'Generate unit tests' },
    { type: 'qa', name: 'QA Automation', desc: 'E2E tests & reports' },
    { type: 'review', name: 'Feature Review', desc: 'Summarize & validate' },
  ]},
  { title:'Integrations', items:[
  { type: 'llm', name: 'LLM', desc: 'Call an LLM with a prompt' },
    { type: 'http', name: 'HTTP', desc: 'Call HTTP API' },
    { type: 'tool', name: 'Tool', desc: 'Run external tool' },
    { type: 'mcp_write', name: 'MCP Write', desc: 'Write to context' },
    { type: 'mcp_read', name: 'MCP Read', desc: 'Read from context' },
    { type: 'vector_upsert', name: 'Vector Upsert', desc: 'Add to vector DB' },
    { type: 'vector_query', name: 'Vector Query', desc: 'Search vector DB' },
    { type: 'acp_send', name: 'ACP Send', desc: 'Send message to agent' },
    { type: 'acp_recv', name: 'ACP Receive', desc: 'Consume agent inbox' },
  ]},
]

export default function NodePalette() {
  const setLastPalette = useFlowStore(s => s.setLastPalette)
  const addNodeFromPalette = useFlowStore(s => s.addNodeFromPalette)

  const onDragStart = (e, type) => {
    e.dataTransfer.setData('application/agent-type', type)
    e.dataTransfer.effectAllowed = 'move'
    setLastPalette(type)
  }

  // collapsible state persisted in localStorage
  const [open, setOpen] = useState(() => {
    try {
      const saved = JSON.parse(localStorage.getItem('palette_open') || '{}')
      // default: open first group, others collapsed
      return { Core: true, 'Design & Build': false, Integrations: false, ...saved }
    } catch { return { Core: true, 'Design & Build': false, Integrations: false } }
  })
  useEffect(() => { try { localStorage.setItem('palette_open', JSON.stringify(open)) } catch {} }, [open])

  const toggle = (title) => setOpen(o => ({ ...o, [title]: !o[title] }))

  return (
    <div className="palette">
      <div className="section-title" style={{display:'flex', alignItems:'center', justifyContent:'space-between'}}>
        <span>Agent Palette</span>
      </div>
      {GROUPS.map(g => (
        <div key={g.title} className={`palette-group ${open[g.title] ? '' : 'collapsed'}`}>
          <button className="group-header" onClick={() => toggle(g.title)} aria-expanded={!!open[g.title]}>
            <span className={`caret ${open[g.title] ? 'open' : ''}`}>▸</span>
            <span className="group-title">{g.title}</span>
          </button>
          <div className="group-body">
            {g.items.map(p => (
              <div key={p.type} className="item" draggable onDragStart={(e)=>onDragStart(e, p.type)} onClick={() => { setLastPalette(p.type); addNodeFromPalette({ ...p, type: p.type }) }} title="Drag or click to add">
                <div className="name"><Icon name={p.type} className="icon" /> {p.name}</div>
                <div className="desc">{p.desc}</div>
              </div>
            ))}
          </div>
        </div>
      ))}
    </div>
  )
}