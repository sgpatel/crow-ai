import React from 'react'
import useFlowStore from '../store/flowStore'
import Editor from '@monaco-editor/react'

export default function PropertiesPanel() {
  const selected = useFlowStore(s => s.selectedNode)
  const setNodeConfig = useFlowStore(s => s.setNodeConfig)
  const selectNodeById = useFlowStore(s => s.selectNodeById)
  const nodes = useFlowStore(s => s.nodes)
  const removeNode = useFlowStore(s => s.removeNode)
  const clearSelection = useFlowStore(s => s.clearSelection)

  if (!selected) {
    return (
      <div className="props">
        <div className="section-title">Properties</div>
        <div>Select a node to edit its configuration.</div>
        <div className="section-title" style={{marginTop:16}}>Agents</div>
        {nodes.map(n => (
          <div key={n.id} className="palette item" onClick={()=>selectNodeById(n.id)}>
            <div className="name">{n.data.emoji} {n.data.label}</div>
            <div className="desc">{n.data.type}</div>
          </div>
        ))}
      </div>
    )
  }

  const cfg = selected.data.config || {}
  const handleChange = (field, value) => setNodeConfig(selected.id, { ...cfg, [field]: value })

  return (
    <div className="props">
      <div style={{display:'flex', alignItems:'center', gap:8}}>
        <button onClick={clearSelection} title="Back to agent list" style={{padding:'4px 8px'}}>← Back</button>
        <div className="section-title" style={{margin:0}}>Agent: {selected.data.label}</div>
        <button style={{marginLeft:'auto'}} onClick={()=>removeNode(selected.id)}>Delete</button>
      </div>
      <div className="row">
        <label>Flow Name</label>
        <input value={selected.data.flowName || ''} onChange={e => setNodeConfig(selected.id, { ...cfg }, { flowName: e.target.value })} placeholder="default" />
      </div>
      {['http'].includes(selected.data.typeId) && (
        <>
          <div className="row">
            <label>Method</label>
            <input value={cfg.method || ''} onChange={e => handleChange('method', e.target.value)} placeholder="GET/POST" />
          </div>
          <div className="row">
            <label>URL</label>
            <input value={cfg.url || ''} onChange={e => handleChange('url', e.target.value)} placeholder="https://api.example.com" />
          </div>
          <div className="row">
            <label>Headers (JSON)</label>
            <textarea rows={3} value={cfg.headers || ''} onChange={e => handleChange('headers', e.target.value)} placeholder='{"Authorization":"Bearer ..."}' />
          </div>
            <div className="row">
            <label>Body template</label>
            <textarea rows={4} value={cfg.body || ''} onChange={e => handleChange('body', e.target.value)} placeholder='{"id":"{id}"}' />
          </div>
        </>
      )}
      {['branching','condition'].includes(selected.data.typeId) && (
        <div className="row">
          <label>Condition Expression (JS-like on context)</label>
          <input value={cfg.expr || cfg.condition || ''} onChange={e => handleChange('expr', e.target.value)} placeholder="ctx.qa.passed > 40" />
        </div>
      )}

      {['mcp_write','mcp_read'].includes(selected.data.typeId) && (
        <>
          <div className="row"><label>Session ID</label>
            <input value={cfg.sessionId || ''} onChange={e => handleChange('sessionId', e.target.value)} placeholder="demo" />
          </div>
          <div className="row"><label>Key (optional for read)</label>
            <input value={cfg.key || ''} onChange={e => handleChange('key', e.target.value)} placeholder="lastOutput" />
          </div>
          {selected.data.typeId === 'mcp_write' && (
            <div className="row"><label>Value (JSON)</label>
              <textarea rows={4} value={cfg.value || ''} onChange={e => handleChange('value', e.target.value)} placeholder='{"note":"value"}' />
            </div>
          )}
        </>
      )}
      {['vector_upsert'].includes(selected.data.typeId) && (
        <>
          <div className="row"><label>Item ID</label>
            <input value={cfg.id || ''} onChange={e => handleChange('id', e.target.value)} placeholder="doc-123" />
          </div>
          <div className="row"><label>Text</label>
            <textarea rows={3} value={cfg.text || ''} onChange={e => handleChange('text', e.target.value)} placeholder="Document text..." />
          </div>
          <div className="row"><label>Vector (JSON array, optional)</label>
            <textarea rows={2} value={cfg.vector || ''} onChange={e => handleChange('vector', e.target.value)} placeholder="[0.1, 0.2, ...]" />
          </div>
        </>
      )}
      {['vector_query'].includes(selected.data.typeId) && (
        <>
          <div className="row"><label>Query Text</label>
            <textarea rows={3} value={cfg.text || ''} onChange={e => handleChange('text', e.target.value)} placeholder="search terms" />
          </div>
          <div className="row"><label>Top K</label>
            <input value={cfg.topK || 5} onChange={e => handleChange('topK', e.target.value)} placeholder="5" />
          </div>
        </>
      )}
      {['acp_send'].includes(selected.data.typeId) && (
        <>
          <div className="row"><label>To Agent</label>
            <input value={cfg.to || ''} onChange={e => handleChange('to', e.target.value)} placeholder="reviewer" />
          </div>
        </>
      )}
      {['acp_recv'].includes(selected.data.typeId) && (
        <>
          <div className="row"><label>Agent ID</label>
            <input value={cfg.agentId || ''} onChange={e => handleChange('agentId', e.target.value)} placeholder="reviewer" />
          </div>
          <div className="row"><label>Max</label>
            <input value={cfg.max || 10} onChange={e => handleChange('max', e.target.value)} placeholder="10" />
          </div>
        </>
      )}
      {['tool'].includes(selected.data.typeId) && (
        <>
          <div className="row"><label>Mode</label>
            <select value={cfg.mode || 'echo'} onChange={e => handleChange('mode', e.target.value)}>
              <option value="echo">echo</option>
              <option value="shell">shell</option>
              <option value="python">python</option>
            </select>
          </div>
          { (cfg.mode || 'echo') === 'echo' && (
            <div className="row"><label>Payload (JSON or text)</label>
              <textarea rows={3} value={cfg.payload || ''} onChange={e => handleChange('payload', e.target.value)} placeholder='{"msg":"hello"}' />
            </div>
          )}
          { (cfg.mode) === 'shell' && (
            <>
              <div className="row"><label>Command</label>
                <input value={cfg.command || ''} onChange={e => handleChange('command', e.target.value)} placeholder="echo" />
              </div>
              <div className="row"><label>Args</label>
                <input value={cfg.args || ''} onChange={e => handleChange('args', e.target.value)} placeholder="hello world" />
              </div>
              <div className="row"><label>Env (JSON)</label>
                <textarea rows={2} value={cfg.env || ''} onChange={e => handleChange('env', e.target.value)} placeholder='{"KEY":"VALUE"}' />
              </div>
              <div className="row"><label>CWD</label>
                <input value={cfg.cwd || ''} onChange={e => handleChange('cwd', e.target.value)} placeholder="/tmp" />
              </div>
              <div className="row"><label>Stdin</label>
                <textarea rows={2} value={cfg.stdin || ''} onChange={e => handleChange('stdin', e.target.value)} placeholder="input text" />
              </div>
              <div className="row"><label>Timeout (s)</label>
                <input value={cfg.timeout || 10} onChange={e => handleChange('timeout', e.target.value)} placeholder="10" />
              </div>
            </>
          )}
          { (cfg.mode) === 'python' && (
            <>
              <div className="row"><label>Timeout (s)</label>
                <input value={cfg.timeout || 10} onChange={e => handleChange('timeout', e.target.value)} placeholder="10" />
              </div>
              <div className="row"><label>Python Code</label>
                <div style={{height:180, border:'1px solid #2a3160', borderRadius:8, overflow:'hidden'}}>
                  <Editor
                    height="180px"
                    defaultLanguage="python"
                    theme="vs-dark"
                    value={cfg.code || ''}
                    onChange={(val)=> handleChange('code', val || '')}
                    options={{ minimap:{enabled:false}, fontSize:13 }}
                  />
                </div>
              </div>
              <div style={{fontSize:11, opacity:0.7}}>Context available as variable 'context'. Assign output to variable 'result'.</div>
            </>
          )}
        </>
      )}
      <div className="row">
        <label>Code (advanced)</label>
        <div style={{height: 240, border:'1px solid #2a3160', borderRadius:8, overflow:'hidden'}}>
          <Editor
            height="240px"
            defaultLanguage="javascript"
            theme="vs-dark"
            value={cfg.code || ''}
            onChange={(val)=> handleChange('code', val || '')}
            options={{ minimap:{enabled:false}, fontSize:13 }}
          />
        </div>
      </div>
      {selected.data.typeId === 'vector_query' && (
        <div style={{fontSize:11, background:'#101632', padding:8, border:'1px dashed #2a3160', borderRadius:8, marginBottom:8}}>
          After running, edge labels to downstream nodes can be set (e.g. top1, top2, ...). First result id will also be in context.selected/context.input.
        </div>
      )}
    </div>
  )
}