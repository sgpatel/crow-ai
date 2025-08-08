import React, { useEffect } from 'react'
import FlowCanvas from './components/FlowCanvas'
import NodePalette from './components/NodePalette'
import PropertiesPanel from './components/PropertiesPanel'
import LogPanel from './components/LogPanel'
import Toolbar from './components/Toolbar'
import ContextInspector from './components/ContextInspector'
import AcpInbox from './components/AcpInbox'
import { ReactFlowProvider } from '@xyflow/react'
import useFlowStore from './store/flowStore'
import './app.css'

export default function App() {
  const bootstrap = useFlowStore(s => s.bootstrapFromBackend)
  const connectWs = useFlowStore(s => s.connectWs)
  const saveCurrentFlow = useFlowStore(s => s.saveCurrentFlow)
  const activeFlowName = useFlowStore(s => s.activeFlowName)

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

  return (
    <div className="app-shell">
      <aside className="left">
        <div className="brand">
          <span>🧠</span>
          <div>
            <div className="title">Agent Orchestrator</div>
            <div className="subtitle">AI Multi-Agent Workflows</div>
          </div>
        </div>
        <NodePalette />
      </aside>
      <main className="center">
        <Toolbar />
        <ReactFlowProvider>
          <FlowCanvas />
        </ReactFlowProvider>
        <LogPanel />
      </main>
      <aside className="right">
        <PropertiesPanel />
        <ContextInspector />
        <AcpInbox />
      </aside>
    </div>
  )
}
