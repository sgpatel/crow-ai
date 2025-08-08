import { create } from 'zustand'
import { nanoid } from '../utils/nanoid'

const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000'
// Normalize base (drop trailing slash) then append WS path. Also convert http/https to ws/wss correctly.
const normalized = API_BASE.replace(/\/$/, '')
const WS_URL = normalized.replace(/^http/, 'ws') + '/ws/logs'

export default create((set, get) => ({
  nodes: [],
  edges: [],
  logs: [],
  selectedNode: null,
  debug: true,
  setDebug: (v) => set({ debug: v }),
  lastPalette: 'requirement',
  currentRunId: null,
  ws: null,
  simulation: false,
  setSimulation: (v) => set({ simulation: v }),
  // signals for manual canvas actions
  fitViewSignal: 0,
  centerSelectedSignal: 0,
  triggerFitView: () => set(s => ({ fitViewSignal: s.fitViewSignal + 1 })),
  triggerCenterSelected: () => set(s => ({ centerSelectedSignal: s.centerSelectedSignal + 1 })),

  addLog: (entry) => set(state => ({ logs: [...state.logs, { id: nanoid(), ...entry }] })),
  clearLogs: () => set({ logs: [] }),

  connectWs: () => {
    try {
      const ws = new WebSocket(WS_URL)
      ws.onopen = () => console.log('WS connected')
      ws.onmessage = (ev) => {
        try {
          const msg = JSON.parse(ev.data)
          if (msg.type === 'log') {
            get().addLog(msg)
          }
        } catch {}
      }
      ws.onclose = () => console.log('WS closed')
      set({ ws })
    } catch (e) {
      console.error('WS error', e)
    }
  },

  bootstrapFromBackend: async () => {
    try {
      const res = await fetch(API_BASE + '/flows/export')
      if (res.ok) {
        const flow = await res.json()
        const flowNodes = (flow.nodes || []).map((n, i) => ({
          // ensure required props
          id: n.id || nanoid(),
          type: n.type || 'agent',
          data: { ...(n.data || {}), id: (n.data && n.data.id) || n.id || nanoid() },
          position: n.position || { x: 100 + (i % 4) * 260, y: 80 + Math.floor(i / 4) * 180 }
        }))
        const flowEdges = (flow.edges || []).map(e => ({ id: e.id || `${e.source}-${e.target}`, ...e }))
        set({ nodes: flowNodes, edges: flowEdges })
      }
    } catch {}
  },

  setLastPalette: (t) => set({ lastPalette: t }),
  addNodeAt: (typeId, position) => set(state => {
    const map = {
      trigger:'🟢', requirement:'📝', hld:'🧱', lld:'📐', coding:'💻', junit:'🧪', qa:'🤖', review:'🔎', branching:'🌿', condition:'⚖️', http:'🌐', tool:'🛠️', mcp_write:'🧬', mcp_read:'🧬', vector_upsert:'🧩', vector_query:'🧭', acp_send:'📤', acp_recv:'📥'
    }
    const labelMap = {
      trigger:'Trigger', requirement:'Requirement Intake', hld:'High-Level Design', lld:'Low-Level Design', coding:'Coding', junit:'JUnit Writer', qa:'QA Automation', review:'Feature Review', branching:'Branching', condition:'Condition', http:'HTTP', tool:'Tool', mcp_write:'MCP Write', mcp_read:'MCP Read', vector_upsert:'Vector Upsert', vector_query:'Vector Query', acp_send:'ACP Send', acp_recv:'ACP Receive'
    }
    const id = nanoid()
    const node = { id, type:'agent', position, data:{ id, label: labelMap[typeId] || 'Agent', emoji: map[typeId] || '⚙️', type: labelMap[typeId] || 'Agent', typeId, status:'idle', config:{} } }
    return { nodes: [...state.nodes, node] }
  }),
  addNodeFromPalette: (p) => set(state => {
    const id = nanoid()
    const node = {
      id, type:'agent', position:{x:100 + state.nodes.length*40, y:300},
      data: { id, label: p.name, emoji: p.emoji, type: p.name, typeId: p.type, status:'idle', config:{} }
    }
    return { nodes: [...state.nodes, node] }
  }),

  setNodeConfig: (id, cfg, extra={}) => set(state => {
    const updatedNodes = state.nodes.map(n => n.id === id ? { ...n, data: { ...n.data, ...extra, config: cfg } } : n)
    const updatedSelected = state.selectedNode && state.selectedNode.id === id
      ? { ...state.selectedNode, data: { ...state.selectedNode.data, ...extra, config: cfg } }
      : state.selectedNode
    return { nodes: updatedNodes, selectedNode: updatedSelected }
  }),

  selectNodeById: (id) => set(state => ({ selectedNode: state.nodes.find(n => n.id === id) || null })),
  clearSelection: () => set({ selectedNode: null }),

  onNodesChange: (changes) => set(state => {
    let nodes = [...state.nodes]
    for (const c of changes) {
      if (c.type === 'position') {
        nodes = nodes.map(n => n.id === c.id ? { ...n, position: c.position } : n)
      }
      if (c.type === 'remove') {
        nodes = nodes.filter(n => n.id !== c.id)
      }
    }
    const selectedNode = state.selectedNode && nodes.some(n => n.id === state.selectedNode.id) ? state.selectedNode : null
    return { nodes, selectedNode }
  }),

  onEdgesChange: (changes) => set(state => {
    let edges = [...state.edges]
    for (const c of changes) {
      if (c.type === 'remove') edges = edges.filter(e => e.id !== c.id)
      if (c.type === 'select') edges = edges.map(e => e.id === c.id ? { ...e, selected: c.selected } : e)
    }
    return { edges }
  }),

  onConnect: (conn) => set(state => {
    const id = conn.id || (conn.source + '-' + (conn.sourceHandle || 'out') + '>' + conn.target + (conn.targetHandle ? ':'+conn.targetHandle : ''))
    if (state.edges.some(e => e.id === id)) return { edges: state.edges }
    let label
    const srcNode = state.nodes.find(n => n.id === conn.source)
    if (srcNode && srcNode.data?.typeId === 'vector_query') {
      const existingOut = state.edges.filter(e => e.source === conn.source).length
      label = 'top' + (existingOut + 1)
    }
    const edge = { id, source: conn.source, target: conn.target, sourceHandle: conn.sourceHandle, targetHandle: conn.targetHandle, label }
    return { edges: [...state.edges, edge] }
  }),

  removeElements: ({ nodes: removeNodes = [], edges: removeEdges = [] }) => set(state => {
    const removeNodeIds = new Set(removeNodes.map(n => n.id))
    const removeEdgeIds = new Set(removeEdges.map(e => e.id))
    const nodes = state.nodes.filter(n => !removeNodeIds.has(n.id))
    const edges = state.edges.filter(e => !removeEdgeIds.has(e.id) && !removeNodeIds.has(e.source) && !removeNodeIds.has(e.target))
    const selectedNode = state.selectedNode && nodes.some(n => n.id === state.selectedNode.id) ? state.selectedNode : null
    return { nodes, edges, selectedNode }
  }),

  removeNode: (id) => set(state => {
    const nodes = state.nodes.filter(n => n.id !== id)
    const edges = state.edges.filter(e => e.source !== id && e.target !== id)
    const selectedNode = state.selectedNode && state.selectedNode.id === id ? null : state.selectedNode
    return { nodes, edges, selectedNode }
  }),

  exportFlow: async () => {
    const data = await (await fetch(API_BASE + '/flows/export')).json().catch(()=>null)
    const flow = data && data.nodes ? data : { nodes: get().nodes, edges: get().edges }
    const blob = new Blob([JSON.stringify(flow, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a'); a.href = url; a.download = 'flow.json'; a.click()
    URL.revokeObjectURL(url)
  },

  importFlow: async (file) => {
    const text = await file.text()
    const flow = JSON.parse(text)
    const res = await fetch(API_BASE + '/flows/import', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({ flow }) })
    if (res.ok) {
      set({ nodes: flow.nodes || [], edges: flow.edges || [] })
      get().addLog({ agentName:'System', flowName:'default', message:'Flow imported', status:'info', time: Date.now() })
    } else {
      get().addLog({ agentName:'System', flowName:'default', message:'Import failed', status:'err', time: Date.now() })
    }
  },

  runFlow: async () => {
    get().clearLogs()
    const { debug, simulation } = get()
    const res = await fetch(API_BASE + '/runFlow', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({ context:{}, debug, simulation }) })
    const data = await res.json().catch(()=>null)
    if (data && data.runId) set({ currentRunId: data.runId })
  },

  stopFlow: async () => {
    const id = get().currentRunId
    if (!id) { get().addLog({ agentName:'System', flowName:'default', message:'No active run to stop', status:'warn', time: Date.now() }); return }
    await fetch(`${API_BASE}/stop/${id}`, { method:'POST' })
  },

  runSingleAgent: async (id, opts={}) => {
    const { debug, simulation } = get()
    const res = await fetch(API_BASE + '/runAgent', { method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({ single_id:id, from_here: !!opts.fromHere, context:{}, debug, simulation }) })
    const data = await res.json().catch(()=>null)
    if (data && data.runId) set({ currentRunId: data.runId })
  },

  flowsList: [],
  activeFlowName: 'default',
  fetchFlows: async () => {
    const res = await fetch(API_BASE + '/flows')
    const j = await res.json().catch(()=>null)
    if (j) set({ flowsList: j.flows || [], activeFlowName: j.active || 'default' })
  },
  loadFlowByName: async (name) => {
    const res = await fetch(API_BASE + '/flows/' + name)
    if (res.ok) {
      const flow = await res.json()
      set({ nodes: flow.nodes || [], edges: flow.edges || [], activeFlowName: flow.name || name })
    }
  },
  saveCurrentFlow: async (name, description) => {
    const flow = { name: name || get().activeFlowName || 'unnamed', description, nodes: get().nodes, edges: get().edges }
    await fetch(API_BASE + '/flows/save', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({ flow }) })
    get().fetchFlows()
  },
  deleteFlow: async (name) => {
    await fetch(API_BASE + '/flows/delete', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({ name }) })
    get().fetchFlows()
  },
  activateFlow: async (name) => {
    await fetch(API_BASE + '/flows/activate/' + name, { method:'POST' })
    await get().loadFlowByName(name)
    get().fetchFlows()
  },
  renameFlow: async (oldName, newName, description) => {
    if (!oldName || !newName || oldName === newName) return
    await fetch(API_BASE + '/flows/rename', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({ old_name: oldName, new_name: newName, description }) })
    await get().loadFlowByName(newName)
    get().fetchFlows()
  },
  setEdgeLabel: (id, label) => set(state => ({ edges: state.edges.map(e => e.id === id ? { ...e, label } : e) })),
}))