import React, { useEffect, useRef, useState } from 'react'
import useFlowStore from '../store/flowStore'

export default function Toolbar() {
  const runFlow = useFlowStore(s => s.runFlow)
  const stopFlow = useFlowStore(s => s.stopFlow)
  const importFlow = useFlowStore(s => s.importFlow)
  const exportFlow = useFlowStore(s => s.exportFlow)
  const debug = useFlowStore(s => s.debug)
  const setDebug = useFlowStore(s => s.setDebug)
  const simulation = useFlowStore(s => s.simulation)
  const setSimulation = useFlowStore(s => s.setSimulation)
  const flowsList = useFlowStore(s => s.flowsList)
  const activeFlowName = useFlowStore(s => s.activeFlowName)
  const fetchFlows = useFlowStore(s => s.fetchFlows)
  const saveCurrentFlow = useFlowStore(s => s.saveCurrentFlow)
  const loadFlowByName = useFlowStore(s => s.loadFlowByName)
  const activateFlow = useFlowStore(s => s.activateFlow)
  const renameFlow = useFlowStore(s => s.renameFlow)
  const deleteFlow = useFlowStore(s => s.deleteFlow)
  const canvasMax = useFlowStore(s => s.canvasMax)
  const toggleCanvasMax = useFlowStore(s => s.toggleCanvasMax)
  const logsVisible = useFlowStore(s => s.logsVisible)
  const toggleLogsVisible = useFlowStore(s => s.toggleLogsVisible)
  const resetLayout = useFlowStore(s => s.resetLayout)

  const fileRef = useRef(null)
  const [flowNameInput, setFlowNameInput] = useState('')
  const [renameOld, setRenameOld] = useState('')
  const [renameNew, setRenameNew] = useState('')

  useEffect(()=> { fetchFlows() }, [fetchFlows])

  return (
    <div className="toolbar">
      <button className="primary" onClick={runFlow}>▶ Run</button>
      <button onClick={stopFlow}>⏹ Stop</button>
      <label>
        <input type="checkbox" checked={debug} onChange={e=>setDebug(e.target.checked)} /> Debug
      </label>
      <label>
        <input type="checkbox" checked={simulation} onChange={e=>setSimulation(e.target.checked)} /> Simulation
      </label>

      <div className="spacer" />

      <select value={activeFlowName} onChange={e=>loadFlowByName(e.target.value)}>
        <option value={activeFlowName}>{activeFlowName}</option>
        {flowsList.filter(f=>f.name!==activeFlowName).map(f=> <option key={f.name} value={f.name}>{f.name}</option>)}
      </select>
      <input placeholder="flow name" value={flowNameInput} onChange={e=>setFlowNameInput(e.target.value)} />
      <button onClick={()=>saveCurrentFlow(flowNameInput || activeFlowName)}>💾 Save</button>
      <button onClick={fetchFlows}>↻</button>

      <details className="more">
        <summary>More</summary>
        <div className="dropdown">
          <div className="row" style={{gap:8}}>
            <button onClick={exportFlow}>⬇ Export</button>
            <button onClick={() => fileRef.current?.click()}>⬆ Import</button>
            <input ref={fileRef} type="file" accept="application/json" style={{display:'none'}} onChange={(e)=>{
              const file = e.target.files?.[0]
              if (file) importFlow(file)
              e.target.value = ''
            }} />
          </div>
          <div className="row" style={{gap:8}}>
            <input placeholder="old name" value={renameOld} onChange={e=>setRenameOld(e.target.value)} />
            <input placeholder="new name" value={renameNew} onChange={e=>setRenameNew(e.target.value)} />
            <button onClick={()=>{ renameFlow(renameOld || activeFlowName, renameNew); setRenameOld(''); setRenameNew('') }}>✎ Rename</button>
            <button onClick={()=>{ if (window.confirm('Delete flow ' + (renameOld || activeFlowName) + '?')) deleteFlow(renameOld || activeFlowName) }}>🗑 Delete</button>
          </div>
          <div className="row" style={{gap:8}}>
            <button onClick={toggleCanvasMax}>{canvasMax ? 'Exit Full Canvas' : 'Full Canvas'}</button>
            <button onClick={toggleLogsVisible}>{logsVisible ? 'Hide Logs' : 'Show Logs'}</button>
            <button onClick={resetLayout}>Reset Layout</button>
          </div>
        </div>
      </details>
    </div>
  )
}