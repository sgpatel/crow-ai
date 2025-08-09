import { create } from 'zustand'
import { nanoid } from '../utils/nanoid'
// Predefined prompt templates per agent type (can be extended)
const PROMPT_TEMPLATES = {
  requirement: [
    'Extract clear, testable requirements from the provided user story.',
    'Normalize feature request into structured acceptance criteria.'
  ],
  hld: [
    'Produce a concise high-level architecture outlining main components and interactions.',
    'Summarize system services, data flow, and external integrations.'
  ],
  lld: [
    'Generate low-level design with class/interface signatures and method responsibilities.'
  ],
  coding: [
    'Implement code according to provided low-level design and requirements.'
  ],
  junit: [
    'Write comprehensive unit tests covering edge cases for recent code changes.'
  ],
  qa: [
    'Plan and simulate end-to-end test scenarios; report pass/fail summary.'
  ],
  review: [
    'Review artifacts for completeness, consistency, and adherence to standards.'
  ],
  vector_query: [
    'Retrieve most relevant documents for enrichment; prefer diversity of sources.'
  ],
  http: [
    'Perform external API call and capture concise normalized response summary.'
  ],
  tool: [
    'Execute configured tool and return key result indicators only.'
  ]
}

const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000'
// Normalize base (drop trailing slash) then append WS path. Also convert http/https to ws/wss correctly.
const normalized = API_BASE.replace(/\/$/, '')
const WS_URL = normalized.replace(/^http/, 'ws') + '/ws/logs'

export default create((set, get) => ({
  nodes: [],
  edges: [],
  logs: [],
  // Layout & view
  canvasMax: false,
  toggleCanvasMax: () => set(s => ({ canvasMax: !s.canvasMax })),
  logsVisible: true,
  toggleLogsVisible: () => set(s => ({ logsVisible: !s.logsVisible })),
  resetLayout: () => set(() => {
    try {
      localStorage.setItem('left_width', '280')
      localStorage.setItem('right_width', '380')
      localStorage.setItem('logs_height', '260')
    } catch {}
    return { leftWidth:280, rightWidth:380, logsHeight:260, rightPinned:true, canvasMax:false, logsVisible:true }
  }),
  // UI panel states
  // left panel width (resizable)
  leftWidth: (() => { try { return parseInt(localStorage.getItem('left_width') || '280') } catch { return 280 } })(),
  setLeftWidth: (w) => set(() => { const width = Math.max(180, Math.min(480, Math.round(w))) ; try { localStorage.setItem('left_width', String(width)) } catch {} ; return { leftWidth: width } }),
  // right panel
  rightPinned: true,
  toggleRightPinned: () => set(s => ({ rightPinned: !s.rightPinned })),
  setRightPinned: (v) => set({ rightPinned: !!v }),
  rightTab: (() => { try { return localStorage.getItem('right_tab') || 'properties' } catch { return 'properties' } })(),
  setRightTab: (tab) => set(() => { try { localStorage.setItem('right_tab', tab) } catch {} ; return { rightTab: tab } }),
  rightWidth: (() => { try { return parseInt(localStorage.getItem('right_width') || '380') } catch { return 380 } })(),
  setRightWidth: (w) => set(() => { const width = Math.max(260, Math.min(680, Math.round(w))) ; try { localStorage.setItem('right_width', String(width)) } catch {} ; return { rightWidth: width } }),
  // bottom logs height (resizable)
  logsHeight: (() => { try { return parseInt(localStorage.getItem('logs_height') || '260') } catch { return 260 } })(),
  setLogsHeight: (h) => set(() => { const height = Math.max(140, Math.min(520, Math.round(h))) ; try { localStorage.setItem('logs_height', String(height)) } catch {} ; return { logsHeight: height } }),

  // chat-based flow builder state
  chatHistory: [{ role:'system', content:'Describe the workflow you want to build.' }],
  pendingDiff: null,
  flowChangeStack: [],
  sendChat: async (text) => {
    if (!text || !text.trim()) return
    const userMsg = { role:'user', content: text.trim() }
    const history = [...get().chatHistory, userMsg]
    set({ chatHistory: history, pendingDiff: null })
    const flow = { name: get().activeFlowName || 'default', nodes: get().nodes, edges: get().edges }
    try {
      const res = await fetch(API_BASE + '/chat/flow_build', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({ history, current_flow: flow }) })
      if (!res.ok) throw new Error('chat endpoint failed')
      const data = await res.json()
      set({ chatHistory: data.messages || history, pendingDiff: data.diff || null })
    } catch (e) {
      set({ chatHistory: [...history, { role:'assistant', content:'(error generating diff)'}] })
    }
  },
  applyPendingDiff: () => set(state => {
    if (!state.pendingDiff) return {}
    const snap = { nodes: JSON.parse(JSON.stringify(state.nodes)), edges: JSON.parse(JSON.stringify(state.edges)) }
    let nodes = [...state.nodes]
    let edges = [...state.edges]
    const d = state.pendingDiff
    // removals first
    if (d.remove_node_ids?.length) {
      const rm = new Set(d.remove_node_ids)
      nodes = nodes.filter(n => !rm.has(n.id))
      edges = edges.filter(e => !rm.has(e.source) && !rm.has(e.target))
    }
    if (d.remove_edge_ids?.length) {
      const re = new Set(d.remove_edge_ids)
      edges = edges.filter(e => !re.has(e.id))
    }
    // updates
    if (d.update_nodes?.length) {
      const mapUpd = Object.fromEntries(d.update_nodes.map(n => [n.id, n]))
      nodes = nodes.map(n => mapUpd[n.id] ? { ...n, position: mapUpd[n.id].position || n.position, data: { ...n.data, ...(mapUpd[n.id].data||{}) } } : n)
    }
    // additions
    if (d.add_nodes?.length) {
      const existingIds = new Set(nodes.map(n => n.id))
      d.add_nodes.forEach(n => { if (!existingIds.has(n.id)) nodes.push(n) })
    }
    if (d.add_edges?.length) {
      const existingE = new Set(edges.map(e => e.id))
      d.add_edges.forEach(e => { if (!existingE.has(e.id)) edges.push(e) })
    }
    const stack = [...state.flowChangeStack, snap].slice(-20)
    return { nodes, edges, pendingDiff: null, flowChangeStack: stack }
  }),
  undoLastChange: () => set(state => {
    if (!state.flowChangeStack.length) return {}
    const stack = [...state.flowChangeStack]
    const last = stack.pop()
    return { nodes: last.nodes, edges: last.edges, flowChangeStack: stack }
  }),
  clearPendingDiff: () => set({ pendingDiff: null }),
  // default prompts persisted per agent typeId
  defaultPrompts: (() => {
    try { return JSON.parse(localStorage.getItem('agent_default_prompts') || '{}') } catch { return {} }
  })(),
  setDefaultPrompt: (typeId, prompt) => set(state => {
    const updated = { ...state.defaultPrompts, [typeId]: prompt }
    try { localStorage.setItem('agent_default_prompts', JSON.stringify(updated)) } catch {}
    // apply to existing nodes of that type lacking a prompt
    const nodes = state.nodes.map(n => (n.data?.typeId === typeId && (!n.data?.config?.prompt || n.data.config.prompt === ''))
      ? { ...n, data:{ ...n.data, config:{ ...n.data.config, prompt } } }
      : n)
    return { defaultPrompts: updated, nodes }
  }),
  getTemplatesFor: (typeId) => {
    const base = PROMPT_TEMPLATES[typeId] || []
    const def = get().defaultPrompts[typeId]
    return def && !base.includes(def) ? [def, ...base] : base
  },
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

  addLog: (entry) => set(state => {
    const logs = [...state.logs, { id: nanoid(), ...entry }]
    let nodes = state.nodes
    if (entry.agentName) {
      // map log to node status
      const statusUpdate = (() => {
        if (entry.message === 'Started') return 'running'
        if (entry.status === 'ok') return 'ok'
        if (entry.status === 'err') return 'err'
        return null
      })()
      if (statusUpdate) {
        nodes = nodes.map(n => (n.data?.label === entry.agentName || n.id === entry.agentName) ? { ...n, data: { ...n.data, status: statusUpdate } } : n)
      }
    }
    return { logs, nodes }
  }),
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
      trigger:'🟢', requirement:'📝', hld:'🧱', lld:'📐', coding:'💻', junit:'🧪', qa:'🤖', review:'🔎', branching:'🌿', condition:'⚖️', http:'🌐', llm:'🧠', tool:'🛠️', mcp_write:'🧬', mcp_read:'🧬', vector_upsert:'🧩', vector_query:'🧭', acp_send:'📤', acp_recv:'📥'
    }
    const labelMap = {
      trigger:'Trigger', requirement:'Requirement Intake', hld:'High-Level Design', lld:'Low-Level Design', coding:'Coding', junit:'JUnit Writer', qa:'QA Automation', review:'Feature Review', branching:'Branching', condition:'Condition', http:'HTTP', llm:'LLM', tool:'Tool', mcp_write:'MCP Write', mcp_read:'MCP Read', vector_upsert:'Vector Upsert', vector_query:'Vector Query', acp_send:'ACP Send', acp_recv:'ACP Receive'
    }
    const id = nanoid()
  const defaultPrompt = get().defaultPrompts[typeId] || ((PROMPT_TEMPLATES[typeId] && PROMPT_TEMPLATES[typeId][0]) || undefined)
  const node = { id, type:'agent', position, data:{ id, label: labelMap[typeId] || 'Agent', emoji: map[typeId] || '⚙️', type: labelMap[typeId] || 'Agent', typeId, status:'idle', config:{ ...(defaultPrompt ? { prompt: defaultPrompt } : {}) } } }
    return { nodes: [...state.nodes, node] }
  }),
  addNodeFromPalette: (p) => set(state => {
    const id = nanoid()
  const defaultPrompt = get().defaultPrompts[p.type] || ((PROMPT_TEMPLATES[p.type] && PROMPT_TEMPLATES[p.type][0]) || undefined)
    const node = {
      id, type:'agent', position:{x:100 + state.nodes.length*40, y:300},
      data: { id, label: p.name, emoji: p.emoji, type: p.name, typeId: p.type, status:'idle', config:{ ...(defaultPrompt ? { prompt: defaultPrompt } : {}) } }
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
    const flow = { name: get().activeFlowName || 'default', nodes: get().nodes, edges: get().edges }
    // reset statuses
    set({ nodes: get().nodes.map(n => ({ ...n, data:{ ...n.data, status:'idle'} })) })
    set({ currentRunId: null })
    const res = await fetch(API_BASE + '/runFlow', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({ flow, context:{}, debug, simulation }) })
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
    const flow = { name: get().activeFlowName || 'default', nodes: get().nodes, edges: get().edges }
    // mark this node running immediately for UX
    set({ nodes: get().nodes.map(n => n.id === id ? { ...n, data:{ ...n.data, status:'running'} } : n) })
    set({ currentRunId: null })
    const res = await fetch(API_BASE + '/runAgent', { method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({ flow, single_id:id, from_here: !!opts.fromHere, context:{}, debug, simulation }) })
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

  // Canvas helpers
  viewport: (() => { try { return JSON.parse(localStorage.getItem('rf_viewport') || 'null') } catch { return null } })(),
  setViewport: (v) => set(() => { try { localStorage.setItem('rf_viewport', JSON.stringify(v)) } catch {} ; return { viewport: v } }),
  // MiniMap state
  miniMapVisible: (() => { try { return localStorage.getItem('minimap_visible') !== 'false' } catch { return true } })(),
  toggleMiniMap: () => set(s => { const val = !s.miniMapVisible; try { localStorage.setItem('minimap_visible', String(val)) } catch {} ; return { miniMapVisible: val } }),
  miniMapW: (() => { try { return parseInt(localStorage.getItem('minimap_w') || '180') } catch { return 180 } })(),
  miniMapH: (() => { try { return parseInt(localStorage.getItem('minimap_h') || '120') } catch { return 120 } })(),
  setMiniMapSize: (w, h) => set(() => { const W = Math.max(140, Math.min(320, Math.round(w))); const H = Math.max(90, Math.min(220, Math.round(h))); try { localStorage.setItem('minimap_w', String(W)); localStorage.setItem('minimap_h', String(H)) } catch {} ; return { miniMapW: W, miniMapH: H } }),
  cycleMiniMapSize: () => set(s => { const presets = [[160,100],[200,130],[260,170]]; const idx = presets.findIndex(p => p[0]===s.miniMapW && p[1]===s.miniMapH); const next = presets[(idx+1)%presets.length]; try { localStorage.setItem('minimap_w', String(next[0])); localStorage.setItem('minimap_h', String(next[1])) } catch {} ; return { miniMapW: next[0], miniMapH: next[1] } }),
  miniMapUnlocked: (() => { try { return localStorage.getItem('minimap_unlocked') === 'true' } catch { return false } })(),
  toggleMiniMapUnlocked: () => set(s => { const v = !s.miniMapUnlocked; try { localStorage.setItem('minimap_unlocked', String(v)) } catch {} ; return { miniMapUnlocked: v } }),
  miniMapPos: (() => { try { return JSON.parse(localStorage.getItem('minimap_pos') || 'null') } catch { return null } })(),
  setMiniMapPos: (pos) => set(() => { try { localStorage.setItem('minimap_pos', JSON.stringify(pos)) } catch {} ; return { miniMapPos: pos } }),
  resetMiniMap: () => set(() => { try { localStorage.setItem('minimap_w','180'); localStorage.setItem('minimap_h','120'); localStorage.removeItem('minimap_pos'); localStorage.setItem('minimap_unlocked','false'); localStorage.setItem('minimap_visible','true'); } catch {} ; return { miniMapW:180, miniMapH:120, miniMapPos:null, miniMapUnlocked:false, miniMapVisible:true } }),
}))