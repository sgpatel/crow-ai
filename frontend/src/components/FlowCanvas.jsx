import React, { useEffect, useState, useRef } from 'react'
import useFlowStore from '../store/flowStore'
import { ReactFlow, Background, Controls, MiniMap, useReactFlow, Handle, Position, Panel } from '@xyflow/react'
import '@xyflow/react/dist/style.css'

function AgentNode({ data }) {
  const runAgent = useFlowStore(s => s.runSingleAgent)
  const removeNode = useFlowStore(s => s.removeNode)
  const selectNodeById = useFlowStore(s => s.selectNodeById)
  const setRightPinned = useFlowStore(s => s.setRightPinned)
  const setRightTab = useFlowStore(s => s.setRightTab)
  const status = data.status || 'idle'
  const dotClass = status === 'running' ? 'dot-run' : status === 'ok' ? 'dot-ok' : status === 'err' ? 'dot-err' : 'dot-idle'
  return (
    <div className="node-card" data-status={status} onClick={()=>{ selectNodeById(data.id); setRightPinned(true); setRightTab('properties') }}>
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
      {/* Input on left, outputs on right */}
      <Handle type="target" position={Position.Left} style={{ left: -6 }} />
      {data.typeId === 'branching' || data.typeId === 'condition' ? (
        <>
          <Handle type="source" position={Position.Right} id="true" style={{ right: -6, top: '30%' }} />
          <Handle type="source" position={Position.Right} id="false" style={{ right: -6, top: '70%' }} />
        </>
      ) : (
          <Handle type="source" position={Position.Right} style={{ right: -6 }} />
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
  const miniMapVisible = useFlowStore(s => s.miniMapVisible)
  const toggleMiniMap = useFlowStore(s => s.toggleMiniMap)
  const miniMapW = useFlowStore(s => s.miniMapW)
  const miniMapH = useFlowStore(s => s.miniMapH)
  const cycleMiniMapSize = useFlowStore(s => s.cycleMiniMapSize)
  const setMiniMapSize = useFlowStore(s => s.setMiniMapSize)
  const savedViewport = useFlowStore(s => s.viewport)
  const setViewportState = useFlowStore(s => s.setViewport)
  const miniMapUnlocked = useFlowStore(s => s.miniMapUnlocked)
  const toggleMiniMapUnlocked = useFlowStore(s => s.toggleMiniMapUnlocked)
  const miniMapPos = useFlowStore(s => s.miniMapPos)
  const setMiniMapPos = useFlowStore(s => s.setMiniMapPos)
  const resetMiniMap = useFlowStore(s => s.resetMiniMap)

  const { fitView, setCenter, addNodes, deleteElements, screenToFlowPosition, getViewport, setViewport } = useReactFlow()
  const [edgeDraft, setEdgeDraft] = useState(null)
  const addNodeAt = useFlowStore(s => s.addNodeAt)
  const edgesState = edges
  const setEdgeLabel = useFlowStore(s => s.setEdgeLabel)
  const selectedEdge = edgesState.find(e => e.selected)

  // Zoom UI: container ref and zoom level synced with viewport
  const containerRef = useRef(null)
  const [zoomLevel, setZoomLevel] = useState((savedViewport && savedViewport.zoom) || 1)

  const dragRef = useRef(null)
  const [draggingMM, setDraggingMM] = useState(false) // false | true | 'resize'
  const resizeStart = useRef(null) // {x,y,w,h}

  // Restore viewport on mount
  useEffect(() => {
    if (savedViewport) {
      try { setViewport(savedViewport) } catch {}
    }
  }, [])
  // Persist viewport on move/zoom
  const onMoveEnd = () => {
    try { const vp = getViewport(); setViewportState(vp); setZoomLevel(vp.zoom) } catch {}
  }

  // Helper to apply zoom keeping current screen center
  const clampZ = (z) => Math.max(0.5, Math.min(2, z))
  const applyZoom = (z) => {
    const newZ = clampZ(z)
    const rect = containerRef.current?.getBoundingClientRect()
    if (rect) {
      const center = screenToFlowPosition({ x: rect.left + rect.width / 2, y: rect.top + rect.height / 2 })
      setCenter(center.x, center.y, { zoom: newZ, duration: 0 })
      setZoomLevel(newZ)
    } else {
      try { const vp = getViewport(); setViewport({ ...vp, zoom: newZ }); setZoomLevel(newZ) } catch {}
    }
  }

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
    // Disable right-click context menu
    event.preventDefault()
    setContextMenu(null)
    return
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
    // Horizontal orientation: layer index maps to X, node index within layer maps to Y
    const spacingX = 300, spacingY = 170
    const positioned = []
    layers.forEach((layer, li) => {
      layer.forEach((id, idx) => {
        const n = nodes.find(nn => nn.id === id)
        if (!n) return
        positioned.push({ ...n, position: { x: 80 + li * spacingX, y: 60 + idx * spacingY } })
      })
    })
    useFlowStore.setState({ nodes: positioned })
    triggerFitView()
  }

  useEffect(() => {
    const onMove = (e) => {
      if (!draggingMM || !miniMapUnlocked) return
      e.preventDefault()
      if (draggingMM === 'resize') {
        if (!resizeStart.current) return
        const dx = e.clientX - resizeStart.current.x
        const dy = e.clientY - resizeStart.current.y
        setMiniMapSize(resizeStart.current.w + dx, resizeStart.current.h + dy)
        return
      }
      const wrap = dragRef.current?.closest('.react-flow')
      if (!wrap) return
      const rect = wrap.getBoundingClientRect()
      const x = e.clientX - rect.left - miniMapW
      const y = e.clientY - rect.top - miniMapH
      const pos = { x: Math.max(8, Math.min(rect.width - miniMapW - 8, x)), y: Math.max(8, Math.min(rect.height - miniMapH - 8, y)) }
      setMiniMapPos(pos)
    }
    const onUp = () => { setDraggingMM(false); resizeStart.current = null }
    window.addEventListener('mousemove', onMove, { passive:false })
    window.addEventListener('mouseup', onUp)
    return () => { window.removeEventListener('mousemove', onMove); window.removeEventListener('mouseup', onUp) }
  }, [draggingMM, miniMapUnlocked, miniMapW, miniMapH, setMiniMapPos, setMiniMapSize])

  return (
    <div className="canvas-wrap" ref={containerRef}>
      <div style={{position:'absolute', top:8, left:8, zIndex:20, display:'flex', gap:6}}>
        <button onClick={triggerFitView}>Fit</button>
        <button onClick={triggerCenterSelected} disabled={!selectedNode}>Center</button>
        <button onClick={autoLayout}>Layout</button>
      </div>
      <ReactFlow
        style={{ width:'100%', height:'100%' }}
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
          const position = screenToFlowPosition({ x: e.clientX, y: e.clientY })
          addNodeAt(typeId, position)
        }}
        onMoveEnd={onMoveEnd}
        fitView={false}
        attributionPosition="top-right"
      >
        {/* Docked (default) MiniMap in bottom-right via Panel when locked; draggable when unlocked */}
        {!miniMapUnlocked ? (
          <Panel position="bottom-right" style={{ background:'transparent', border:'none', boxShadow:'none', padding:0, display:'flex', alignItems:'flex-end', gap:8 }}>
            {miniMapVisible && (
              <div style={{ display:'flex', flexDirection:'column', alignItems:'flex-end', gap:6 }}>
                <div style={{ position:'relative', width: miniMapW, height: miniMapH }}>
                  <MiniMap style={{ width: '100%', height: '100%' }} zoomable pannable />
                </div>
                <div style={{ display:'flex', gap:6 }}>
                  <button onClick={cycleMiniMapSize} title="Resize MiniMap">Size</button>
                  <button onClick={resetMiniMap} title="Reset MiniMap to default">Reset</button>
                  <button onClick={toggleMiniMapUnlocked} title="Unlock to drag/resize">Unlock</button>
                  <button onClick={toggleMiniMap} title="Hide MiniMap">Hide</button>
                </div>
              </div>
            )}
            {!miniMapVisible && (
              <button onClick={toggleMiniMap} title="Show MiniMap">Show MiniMap</button>
            )}
          </Panel>
        ) : (
          miniMapVisible && (
            <div ref={dragRef} style={{ position:'absolute', left: miniMapPos?.x ?? undefined, top: miniMapPos?.y ?? undefined, right: miniMapPos ? undefined : 12, bottom: miniMapPos ? undefined : 12, zIndex:40 }}>
              <div style={{ position:'relative', background:'rgba(0,0,0,0.0)' }}>
                <MiniMap style={{ width: miniMapW, height: miniMapH, boxShadow:'0 6px 18px rgba(0,0,0,.35)' }} zoomable pannable />
                {/* drag handle at header */}
                <div onMouseDown={(e) => { e.preventDefault(); setDraggingMM(true) }} title="Drag MiniMap" style={{ position:'absolute', left:0, top:-26, padding:'4px 8px', background:'#0f172a', border:'1px solid #223155', borderRadius:6, fontSize:11, cursor:'move', display:'flex', alignItems:'center', gap:6 }}>
                  MiniMap
                  <button onClick={(e)=>{ e.stopPropagation(); toggleMiniMapUnlocked() }} style={{fontSize:11}}>Lock</button>
                  <button onClick={(e)=>{ e.stopPropagation(); cycleMiniMapSize() }} style={{fontSize:11}}>Size</button>
                  <button onClick={(e)=>{ e.stopPropagation(); resetMiniMap() }} style={{fontSize:11}}>Reset</button>
                  <button onClick={(e)=>{ e.stopPropagation(); toggleMiniMap() }} style={{fontSize:11}}>Hide</button>
                </div>
                {/* resize grip in bottom-right */}
                <div onMouseDown={(e)=>{ e.preventDefault(); resizeStart.current = { x:e.clientX, y:e.clientY, w: miniMapW, h: miniMapH }; setDraggingMM('resize') }} style={{ position:'absolute', right:-6, bottom:-6, width:14, height:14, cursor:'nwse-resize', background:'linear-gradient(135deg, #2a3c5f, #0f172a)', borderRadius:4, border:'1px solid #223155' }} title="Resize MiniMap" />
              </div>
            </div>
          )
        )}
        <Controls position="top-left" showInteractive={true} />
        <Background gap={16} />
      </ReactFlow>

      {/* Bottom-center Zoom controls */}
      <div style={{ position:'absolute', left:'50%', bottom:10, transform:'translateX(-50%)', background:'#0f172a', border:'1px solid #223155', borderRadius:10, padding:'6px 10px', display:'flex', alignItems:'center', gap:8, zIndex:30 }}>
        <button onClick={() => applyZoom(zoomLevel - 0.1)} title="Zoom Out">-</button>
        <input type="range" min={0.5} max={2} step={0.05} value={zoomLevel} onChange={(e)=> applyZoom(parseFloat(e.target.value))} style={{ width:160 }} />
        <button onClick={() => applyZoom(zoomLevel + 0.1)} title="Zoom In">+</button>
        <span style={{ width:48, textAlign:'center', fontSize:12, opacity:.8 }}>{Math.round(zoomLevel*100)}%</span>
        <button onClick={() => applyZoom(1)} title="Reset to 100%">100%</button>
        <button onClick={triggerFitView} title="Fit to screen">Fit</button>
      </div>

  {/* Right-click add-node menu disabled */}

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
