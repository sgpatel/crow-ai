import React, { useEffect, useState } from 'react'
import useFlowStore from '../store/flowStore'
import { ReactFlow, Background, Controls, MiniMap, useReactFlow, Handle, Position } from '@xyflow/react'
import '@xyflow/react/dist/style.css'
// Edge label suggestion: we look at vector_query node output context (not persisted here) – provide quick buttons for common labels.

function AgentNode({ data }) {
  const runAgent = useFlowStore(s => s.runSingleAgent)
  const removeNode = useFlowStore(s => s.removeNode)
  const selectNodeById = useFlowStore(s => s.selectNodeById)
  const status = data.status || 'idle'
  const dotClass = status === 'running' ? 'dot-run' : status === 'ok' ? 'dot-ok' : status === 'err' ? 'dot-err' : 'dot-idle'
  return (
    <div className="node-card" onClick={()=>selectNodeById(data.id)}>
      <div className="header">
        <div>
          <span className={`status-dot ${dotClass}`} /> <span className="title">{data.emoji} {data.label}</span>
          <div className="meta">{data.type}</div>
        </div>
        <div className="actions">
          <button onClick={(e)=>{ e.stopPropagation(); runAgent(data.id) }}>Run</button>
          <button onClick={(e)=>{ e.stopPropagation(); runAgent(data.id, { fromHere: true }) }}>From</button>
          <button onClick={(e)=>{ e.stopPropagation(); removeNode(data.id) }} title="Delete">✕</button>
        </div>
      </div>
      <div className="body">
        <span className="badge">Flow: {data.flowName || 'default'}</span>
      </div>
      <Handle type="target" position={Position.Top} />
      {data.typeId === 'branching' || data.typeId === 'condition' ? (
        <>
          <Handle type="source" position={Position.Bottom} id="true" style={{ left: '25%' }} />
            <Handle type="source" position={Position.Bottom} id="false" style={{ left: '75%' }} />
        </>
      ) : (
        <Handle type="source" position={Position.Bottom} />
      )}
    </div>
  )
}

const nodeTypes = { agent: AgentNode }

export default function FlowCanvas() {
  const nodes = useFlowStore(s => s.nodes)
  const edges = useFlowStore(s => s.edges)
  const onNodesChange = useFlowStore(s => s.onNodesChange)
  const onEdgesChange = useFlowStore(s => s.onEdgesChange)
  const onConnect = useFlowStore(s => s.onConnect)
  const selectedNode = useFlowStore(s => s.selectedNode)
  const fitViewSignal = useFlowStore(s => s.fitViewSignal)
  const centerSelectedSignal = useFlowStore(s => s.centerSelectedSignal)
  const triggerFitView = useFlowStore(s => s.triggerFitView)
  const triggerCenterSelected = useFlowStore(s => s.triggerCenterSelected)

  const { fitView, setCenter, addNodes, deleteElements, project } = useReactFlow()
  const [edgeDraft, setEdgeDraft] = useState(null)
  const addNodeAt = useFlowStore(s => s.addNodeAt)
  const edgesState = edges
  const setEdgeLabel = useFlowStore(s => s.setEdgeLabel)
  const selectedEdge = edgesState.find(e => e.selected)

  useEffect(() => { if (fitViewSignal) fitView({ padding: 0.2, duration: 600 }) }, [fitViewSignal, fitView])
  useEffect(() => {
    if (!centerSelectedSignal || !selectedNode) return
    const n = nodes.find(n => n.id === selectedNode.id)
    if (!n) return
    const x = (n.position?.x || 0) + (n.width || 0) / 2
    const y = (n.position?.y || 0) + (n.height || 0) / 2
    setCenter(x, y, { zoom: 1.5, duration: 600 })
  }, [centerSelectedSignal, selectedNode, nodes, setCenter])

  useEffect(() => {
    const onKeyDown = (e) => {
      if (e.key === 'Delete') {
        const selectedNodes = nodes.filter(n => n.selected)
        const selectedEdges = edges.filter(e => e.selected)
        if (selectedNodes.length || selectedEdges.length) {
          deleteElements({ nodes: selectedNodes, edges: selectedEdges })
        }
      }
      if ((e.metaKey || e.ctrlKey) && e.key === 'f') {
        e.preventDefault(); triggerFitView()
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [nodes, edges, deleteElements, triggerFitView])

  const [contextMenu, setContextMenu] = useState(null)
  const onCanvasContextMenu = (event) => {
    event.preventDefault()
    const pos = project({ x: event.clientX, y: event.clientY })
    setContextMenu({ mouseX: event.clientX, mouseY: event.clientY, position: pos })
  }

  const nodeTypesList = [
    {typeId: 'trigger', label: 'Trigger'}, {typeId: 'requirement', label: 'Requirement'},
    {typeId: 'hld', label: 'High Level Design'}, {typeId: 'lld', label: 'Low Level Design'},
    {typeId: 'coding', label: 'Coding'}, {typeId: 'junit', label: 'JUnit'},
    {typeId: 'qa', label: 'QA'}, {typeId: 'review', label: 'Review'},
    {typeId: 'branching', label: 'Branching'}, {typeId: 'condition', label: 'Condition'},
    {typeId: 'http', label: 'HTTP'}, {typeId: 'tool', label: 'Tool'},
    {typeId: 'mcp_write', label: 'MCP Write'}, {typeId: 'mcp_read', label: 'MCP Read'},
    {typeId: 'vector_upsert', label: 'Vector Upsert'}, {typeId: 'vector_query', label: 'Vector Query'},
    {typeId: 'acp_send', label: 'ACP Send'}, {typeId: 'acp_recv', label: 'ACP Receive'}
  ]

  const addNodeFromMenu = (typeId) => {
    const id = Math.random().toString(36).slice(2,10)
    const def = nodeTypesList.find(n => n.typeId === typeId)
    addNodes([{ id, type: 'agent', position: contextMenu.position, data: { id, label: def?.label || 'Agent', typeId, emoji:'⚙️', type: def?.label || 'Agent', status:'idle', config:{} } }])
    setContextMenu(null)
  }

  const autoLayout = () => {
    // Build adjacency & indegree
    const indegree = {}
    nodes.forEach(n => { indegree[n.id] = 0 })
    edges.forEach(e => { if (indegree[e.target] != null) indegree[e.target] += 1 })
    // Kahn layering
    const layers = []
    let frontier = Object.keys(indegree).filter(id => indegree[id] === 0)
    const seen = new Set()
    while (frontier.length) {
      layers.push(frontier)
      const next = []
      frontier.forEach(id => {
        seen.add(id)
        edges.filter(e => e.source === id).forEach(e => {
          if (indegree[e.target] != null) {
            indegree[e.target] -= 1
            if (indegree[e.target] === 0) next.push(e.target)
          }
        })
      })
      frontier = next.filter(id => !seen.has(id))
    }
    // Any remaining (cycles) put in last layer
    const remaining = nodes.map(n=>n.id).filter(id=>!seen.has(id))
    if (remaining.length) layers.push(remaining)
    const spacingX = 240, spacingY = 180
    const positioned = []
    layers.forEach((layer, li) => {
      layer.forEach((id, idx) => {
        const n = nodes.find(nn => nn.id === id)
        if (!n) return
        positioned.push({ ...n, position: { x: 100 + idx * spacingX, y: 80 + li * spacingY } })
      })
    })
    useFlowStore.setState({ nodes: positioned })
    triggerFitView()
  }

  return (
    <div className="canvas-wrap">
      <div style={{position:'absolute', top:8, left:8, zIndex:20, display:'flex', gap:6}}>
        <button onClick={triggerFitView}>Fit</button>
        <button onClick={triggerCenterSelected} disabled={!selectedNode}>Center</button>
        <button onClick={autoLayout}>Layout</button>
      </div>
      <ReactFlow
        nodes={nodes}
        edges={edges}
        nodeTypes={nodeTypes}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onConnect={onConnect}
        onContextMenu={onCanvasContextMenu}
        onConnectStart={(e, params) => {
          setEdgeDraft({ source: params.nodeId, sourceHandle: params.handleId })
        }}
        onConnectEnd={() => setTimeout(()=> setEdgeDraft(null), 500)}
        onDragOver={(e) => {
          e.preventDefault();
          e.dataTransfer.dropEffect = 'move'
        }}
        onDrop={(e) => {
          e.preventDefault();
          const typeId = e.dataTransfer.getData('application/agent-type')
          if (!typeId) return
          const bounds = e.currentTarget.getBoundingClientRect()
          const position = project({ x: e.clientX - bounds.left, y: e.clientY - bounds.top })
          addNodeAt(typeId, position)
        }}
        fitView={false}
      >
        <MiniMap />
        <Controls />
        <Background gap={16} />
      </ReactFlow>

      {contextMenu && (
        <ul style={{ position:'absolute', top: contextMenu.mouseY, left: contextMenu.mouseX, background:'#222', color:'#fff', padding:'8px', borderRadius:'8px', zIndex:1000, listStyle:'none' }}>
          {nodeTypesList.map(n => (
            <li key={n.typeId} style={{ cursor:'pointer', padding:'4px 8px' }} onClick={() => addNodeFromMenu(n.typeId)}>{n.label}</li>
          ))}
          <li style={{ cursor:'pointer', padding:'4px 8px', color:'#f87171' }} onClick={() => setContextMenu(null)}>Cancel</li>
        </ul>
      )}

      {edgeDraft && (
        <div style={{position:'absolute', bottom:10, left:10, background:'#1e293b', padding:8, borderRadius:8, fontSize:12, display:'flex', gap:6}}>
          <span style={{opacity:0.7}}>Edge label suggestions:</span>
          {['top1','top2','top3','true','false'].map(l => (
            <button key={l} onClick={() => {
              // user will connect then can rename; we set clipboard so after connect user can paste label
              navigator.clipboard.writeText(l).catch(()=>{})
            }}>{l}</button>
          ))}
          <span style={{opacity:0.5}}>Copied on click</span>
        </div>
      )}

      {selectedEdge && (
        <div style={{position:'absolute', bottom:10, right:10, background:'#1e293b', padding:10, borderRadius:8, fontSize:12, minWidth:220, display:'flex', flexDirection:'column', gap:6}}>
          <div style={{fontWeight:600}}>Edge: {selectedEdge.source} → {selectedEdge.target}</div>
          <input value={selectedEdge.label || ''} onChange={e=> setEdgeLabel(selectedEdge.id, e.target.value)} placeholder="label" />
          <div style={{display:'flex', flexWrap:'wrap', gap:4}}>
            {['top1','top2','top3','true','false','yes','no','pass','fail'].map(sug => (
              <button key={sug} onClick={()=> setEdgeLabel(selectedEdge.id, sug)}>{sug}</button>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
