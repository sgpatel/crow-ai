import React, { useEffect, useRef, useState } from 'react'
import FlowCanvas from './components/FlowCanvas'
import NodePalette from './components/NodePalette'
import PropertiesPanel from './components/PropertiesPanel'
import LogPanel from './components/LogPanel'
import Toolbar from './components/Toolbar'
import ContextInspector from './components/ContextInspector'
import AcpInbox from './components/AcpInbox'
import ChatBuilder from './components/ChatBuilder'
import { ReactFlowProvider } from '@xyflow/react'
import useFlowStore from './store/flowStore'
import './app.css'

export default function App() {
  const bootstrap = useFlowStore(s => s.bootstrapFromBackend)
  const connectWs = useFlowStore(s => s.connectWs)
  const saveCurrentFlow = useFlowStore(s => s.saveCurrentFlow)
  const activeFlowName = useFlowStore(s => s.activeFlowName)
  const rightPinned = useFlowStore(s => s.rightPinned)
  const rightWidth = useFlowStore(s => s.rightWidth)
  const leftWidth = useFlowStore(s => s.leftWidth)
  const logsHeight = useFlowStore(s => s.logsHeight)
  const toggleRightPinned = useFlowStore(s => s.toggleRightPinned)
  const rightTab = useFlowStore(s => s.rightTab)
  const setRightTab = useFlowStore(s => s.setRightTab)
  const setRightWidth = useFlowStore(s => s.setRightWidth)
  const setLeftWidth = useFlowStore(s => s.setLeftWidth)
  const setLogsHeight = useFlowStore(s => s.setLogsHeight)
  const canvasMax = useFlowStore(s => s.canvasMax)
  const toggleCanvasMax = useFlowStore(s => s.toggleCanvasMax)
  const logsVisible = useFlowStore(s => s.logsVisible)

  const [dragging, setDragging] = useState(null)
  const shellRef = useRef(null)

  useEffect(() => { bootstrap() }, [bootstrap])
  useEffect(() => { connectWs() }, [connectWs])
  useEffect(() => {
    const handler = (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key === 's') {
        e.preventDefault()
        const name = prompt('Save flow as name:', activeFlowName || 'unnamed')
        if (name) saveCurrentFlow(name)
      }
    }
    window.addEventListener('keydown', handler)
    return () => window.removeEventListener('keydown', handler)
  }, [saveCurrentFlow, activeFlowName])

  const clamp = (val, min, max) => Math.max(min, Math.min(max, val))
  useEffect(() => {
    const onMove = (e) => {
      if (!dragging) return
      e.preventDefault()
      const rect = shellRef.current?.getBoundingClientRect()
      if (!rect) return
      if (dragging === 'right') {
        const maxRight = Math.min(680, rect.width - 240) // leave space for center
        const newRight = clamp(rect.right - e.clientX, 200, maxRight)
        setRightWidth(newRight)
      } else if (dragging === 'left') {
        const newLeft = clamp(e.clientX - rect.left, 180, 480)
        setLeftWidth(newLeft)
      } else if (dragging === 'logs') {
        const newLogs = clamp(rect.bottom - e.clientY, 140, 520)
        setLogsHeight(newLogs)
      }
    }
    const onUp = () => setDragging(null)
    window.addEventListener('mousemove', onMove, { passive:false })
    window.addEventListener('mouseup', onUp)
    return () => { window.removeEventListener('mousemove', onMove); window.removeEventListener('mouseup', onUp) }
  }, [dragging, setRightWidth, setLeftWidth, setLogsHeight])

  return (
    <div
      ref={shellRef}
      className={`app-shell ${canvasMax ? 'canvas-max' : ''}`}
      data-logs-hidden={!logsVisible}
      style={{ '--left-w': `${leftWidth}px`, '--right-w': `${rightPinned ? rightWidth : 28}px`, '--logs-h': `${logsVisible ? logsHeight : 0}px` }}
    >
      {/* Left panel */}
      <aside className="left">
        <div className="brand">
          <span>🧠</span>
          <div>
            <div className="title">Agent Orchestrator</div>
            <div className="subtitle">AI Multi-Agent Workflows</div>
          </div>
        </div>
        <div style={{display:'flex', gap:6, margin:'0 0 8px 2px'}}>
          <button onClick={toggleCanvasMax} title={canvasMax ? 'Exit full canvas' : 'Full canvas'}>{canvasMax ? 'Exit Full Canvas' : 'Full Canvas'}</button>
        </div>
        <NodePalette />
        <div className="resizer resizer-left" onMouseDown={(e) => { e.preventDefault(); setDragging('left') }} title="Drag to resize" />
      </aside>
      {/* Center content */}
      <main className="center">
        <Toolbar />
        <ReactFlowProvider>
          <FlowCanvas />
        </ReactFlowProvider>
      </main>
      <div className="center-logs">
        {logsVisible && <LogPanel />}
        {logsVisible && <div className="resizer resizer-logs" onMouseDown={(e) => { e.preventDefault(); setDragging('logs') }} title="Drag to resize logs" />}
      </div>
      {/* Right panel */}
      <aside className="right" data-collapsed={!rightPinned}>
        <div className="panel-toggle">
          <button onClick={toggleRightPinned} title={rightPinned? 'Collapse side panel' : 'Expand side panel'} aria-expanded={rightPinned} aria-controls="right-panel-tabs">{rightPinned ? '→' : '←'}</button>
        </div>
        <div className="tabs" id="right-panel-tabs" role="tablist" aria-label="Right panel tabs">
          {['properties','agents','context','tips','chat'].map(tab => (
            <button
              key={tab}
              className={`tab ${rightTab===tab?'active':''}`}
              onClick={()=>setRightTab(tab)}
              role="tab"
              aria-selected={rightTab===tab}
              aria-current={rightTab===tab ? 'page' : undefined}
            >
              {tab.toUpperCase()}
            </button>
          ))}
        </div>
        <div className="tab-body" role="tabpanel" aria-labelledby={`${rightTab}-tab`}>
          {rightTab === 'properties' && <PropertiesPanel />}
          {rightTab === 'agents' && <AcpInbox />}
          {rightTab === 'context' && <ContextInspector />}
          {rightTab === 'tips' && (
            <div className="props"><div className="section-title">Tips</div><div className="callout">Use edge labels like top1/top2 to direct vector results. Use From to start from a node.</div></div>
          )}
          {rightTab === 'chat' && <ChatBuilder />}
        </div>
        <div className="resizer resizer-right" onMouseDown={(e) => { e.preventDefault(); setDragging('right') }} title="Drag to resize" />
      </aside>
    </div>
  )
}
