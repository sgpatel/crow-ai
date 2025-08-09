# CROW Frontend - Visual Flow Designer

The CROW frontend is a modern React application that provides an intuitive visual interface for designing, managing, and monitoring AI agent workflows. Built with React Flow, Zustand, and Vite, it offers a rich drag-and-drop experience for creating complex multi-agent systems.

## 🎨 User Interface Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        CROW Frontend                           │
├─────────────────────────────────────────────────────────────────┤
│  Toolbar: New | Save | Run | Import/Export | Settings          │
├───────────────────┬─────────────────────────┬───────────────────┤
│   Node Palette    │     Flow Canvas         │  Properties Panel │
│                   │                         │                   │
│ • Agent Types     │ • Visual Flow Editor    │ • Node Config     │
│ • Drag & Drop     │ • Real-time Updates     │ • Parameter Edit  │
│ • Categories      │ • Auto Layout          │ • Validation      │
│ • Search          │ • Zoom Controls        │ • Help Text       │
├───────────────────┴─────────────────────────┼───────────────────┤
│              Log Panel & Execution Monitor  │   Context Panel   │
│                                             │                   │
│ • Real-time Logs  • Run Status             │ • Flow Inspector  │
│ • Error Display   • Progress Tracking       │ • Debug Info      │
│ • WebSocket Feed  • Performance Metrics     │ • Flow Metadata   │
└─────────────────────────────────────────────┴───────────────────┘
```

## ✨ Key Features

### Visual Flow Design
- **Drag & Drop Interface**: Intuitive node placement and connection
- **Real-time Validation**: Immediate feedback on flow structure
- **Auto Layout**: Automatic node positioning and organization
- **Zoom & Pan**: Navigate large flows with precision
- **Grid Snapping**: Align nodes perfectly
- **Minimap**: Overview of large flows

### Agent Management
- **Rich Node Palette**: 18+ agent types with icons and descriptions
- **Properties Panel**: Configure agent parameters and settings
- **Node Validation**: Real-time validation of agent configurations
- **Template Library**: Pre-configured agent templates
- **Custom Agents**: Support for user-defined agent types

### Flow Execution
- **One-Click Execution**: Run entire flows or single agents
- **Real-time Monitoring**: Live status updates during execution
- **Interactive Logs**: Colored, filterable log output
- **Progress Tracking**: Visual indicators of execution progress
- **Error Handling**: Clear error messages and debugging info

### Flow Management
- **Save/Load**: Persistent flow storage with metadata
- **Import/Export**: Share flows as JSON files
- **Version History**: Track changes and revisions
- **Flow Library**: Browse and manage saved flows
- **Search & Filter**: Find flows by name, type, or tags

## 🛠️ Technical Stack

- **React 18**: Modern React with hooks and concurrent features
- **React Flow**: Professional flow diagram library
- **Zustand**: Lightweight state management
- **Vite**: Fast development and build tooling
- **Monaco Editor**: VS Code-like code editing experience
- **WebSocket**: Real-time communication with backend

## 🚀 Installation & Setup

### Prerequisites
- Node.js 18+ 
- npm or yarn package manager
- CROW Backend running on localhost:8000

### Quick Start
```bash
# Navigate to frontend directory
cd crow/frontend

# Install dependencies
npm install

# Start development server
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview
```

### Environment Configuration
```bash
# API Base URL (optional, defaults to localhost:8000)
VITE_API_BASE_URL=http://localhost:8000

# WebSocket URL (optional, auto-detected)
VITE_WS_BASE_URL=ws://localhost:8000
```

## 📁 Component Architecture

```
src/
├── App.jsx                 # Main application component
├── main.jsx               # Application entry point
├── app.css               # Global styles and theme
├── components/           # React components
│   ├── FlowCanvas.jsx    # Main flow visualization
│   ├── NodePalette.jsx   # Agent type selector
│   ├── PropertiesPanel.jsx # Node configuration
│   ├── LogPanel.jsx      # Execution logs display
│   ├── Toolbar.jsx       # Main toolbar actions
│   └── ContextInspector.jsx # Flow debugging info
├── store/                # State management
│   └── flowStore.js      # Zustand store for flow state
└── utils/                # Utility functions
    └── nanoid.js         # ID generation utility
```

## 🎯 Core Components

### FlowCanvas.jsx
The heart of the application - a React Flow-based canvas that:
- Renders nodes and edges visually
- Handles drag-and-drop operations
- Manages user interactions (select, connect, delete)
- Provides zoom and pan controls
- Shows real-time execution status
- Supports keyboard shortcuts

```jsx
// Key features
- Custom node types with status indicators
- Real-time position updates
- Auto-layout algorithms
- Context menus for quick actions
- Minimap for navigation
- Background grid and patterns
```

### NodePalette.jsx
The agent selector panel featuring:
- Categorized agent types
- Drag-and-drop functionality
- Search and filtering
- Agent descriptions and icons
- Collapsible categories
- Recently used agents

```jsx
// Agent categories
- Core: Trigger, LLM, HTTP, Tool
- Logic: Branching, Condition
- Data: Vector Query/Upsert, MCP Read/Write
- Communication: ACP Send/Receive
- Development: Coding, Testing, Review
```

### PropertiesPanel.jsx
Node configuration interface with:
- Dynamic form generation based on node type
- Real-time validation and error display
- Code editor integration for prompts/scripts
- Template selection and management
- Context-sensitive help
- Save/reset functionality

### LogPanel.jsx
Execution monitoring dashboard showing:
- Real-time WebSocket log streaming
- Colored log levels (info, warn, error)
- Filtering by agent, flow, or run ID
- Export logs to file
- Performance metrics
- Execution timeline

### Toolbar.jsx
Main action bar containing:
- Flow management (new, save, load)
- Execution controls (run, stop, debug)
- Import/export functionality
- Settings and preferences
- Help and documentation links

## 🎨 Styling & Theming

### CSS Architecture
- **CSS Custom Properties**: Consistent theming system
- **Component Scoping**: Modular CSS with BEM methodology
- **Responsive Design**: Mobile-friendly layouts
- **Dark Theme**: Professional dark color scheme
- **Animations**: Smooth transitions and micro-interactions

### Color Scheme
```css
:root {
  --primary: #0ea5e9;      /* Sky blue for primary actions */
  --secondary: #64748b;    /* Slate gray for secondary elements */
  --accent: #f59e0b;       /* Amber for warnings and highlights */
  --success: #10b981;      /* Emerald for success states */
  --error: #ef4444;        /* Red for errors and dangers */
  --background: #0f172a;   /* Slate 900 for main background */
  --surface: #1e293b;      /* Slate 800 for cards and panels */
  --border: #334155;       /* Slate 700 for borders */
}
```

### Agent Icons & Visual Identity
Each agent type has a unique emoji icon and color scheme:
- 🟢 Trigger (Green) - Flow entry points
- 🧠 LLM (Blue) - Language model agents
- 🌐 HTTP (Orange) - External API calls
- 🛠️ Tool (Yellow) - Command execution
- ⚖️ Condition (Purple) - Logic branching
- 🧩 Vector (Teal) - Database operations

## 📱 User Experience

### Keyboard Shortcuts
```
Ctrl+S       Save current flow
Ctrl+O       Open flow dialog
Ctrl+Z       Undo last action
Ctrl+Y       Redo last action
Delete       Delete selected nodes/edges
Escape       Clear selection
Space+Drag   Pan canvas
Ctrl+F       Fit flow to screen
Ctrl+1       Zoom to 100%
```

### Mouse Interactions
- **Left Click**: Select nodes/edges
- **Right Click**: Context menu (disabled in current version)
- **Drag**: Move nodes or pan canvas
- **Shift+Click**: Multi-select
- **Ctrl+Click**: Toggle selection
- **Mouse Wheel**: Zoom in/out

### Touch Support
- **Tap**: Select elements
- **Long Press**: Node configuration
- **Pinch**: Zoom in/out
- **Two-finger Drag**: Pan canvas

## 🔧 State Management

### Zustand Store Structure
```javascript
// Flow state
nodes: [],              // Array of flow nodes
edges: [],              // Array of flow connections
selectedNode: null,     // Currently selected node
selectedEdge: null,     // Currently selected edge

// UI state
rightPinned: false,     // Properties panel state
rightTab: 'properties', // Active right panel tab
miniMapVisible: true,   // Minimap visibility
viewport: {...},        // Canvas viewport state

// Execution state
currentRunId: null,     // Active execution ID
logs: [],              // Execution log buffer
debug: false,          // Debug mode flag
simulation: false,     // Simulation mode flag

// Flow management
activeFlowName: 'default', // Current flow name
flowsList: [],         // Available flows list
```

### Actions & Mutations
```javascript
// Node operations
addNode(type, position)     // Add new node
removeNode(id)             // Delete node
updateNodeData(id, data)   // Update node config
selectNode(id)             // Select node for editing

// Edge operations
addEdge(source, target)    // Connect nodes
removeEdge(id)             // Remove connection
updateEdgeLabel(id, label) // Set edge label

// Flow operations
saveFlow(name, description) // Save current flow
loadFlow(name)             // Load saved flow
exportFlow()               // Export to JSON
importFlow(data)           // Import from JSON

// Execution operations
runFlow()                  // Execute entire flow
runAgent(id)               // Execute single agent
stopFlow()                 // Cancel execution
clearLogs()                // Clear log buffer
```

## 🔗 API Integration

### Backend Communication
The frontend communicates with the CROW backend via:

#### REST API Calls
```javascript
// Flow management
GET    /flows              // List saved flows
POST   /flows/save         // Save flow
GET    /flows/{name}       // Load specific flow
POST   /runFlow            // Execute flow

// Agent execution
POST   /runAgent           // Run single agent
POST   /stop/{runId}       // Cancel execution
GET    /runs/{runId}/logs  // Fetch run logs
```

#### WebSocket Connection
```javascript
// Real-time log streaming
const ws = new WebSocket('ws://localhost:8000/ws/logs');

ws.onmessage = (event) => {
  const log = JSON.parse(event.data);
  if (log.type === 'log') {
    addLog(log);
    updateNodeStatus(log.agentId, log.status);
  }
};
```

### Error Handling
- **Network Errors**: Automatic retry with exponential backoff
- **API Errors**: User-friendly error messages
- **WebSocket Disconnects**: Automatic reconnection
- **Validation Errors**: Real-time field validation

## 🧪 Testing & Development

### Development Server
```bash
# Hot reload development
npm run dev

# Custom port
npm run dev -- --port 3000

# Network access
npm run dev -- --host
```

### Build Process
```bash
# Production build
npm run build

# Analyze bundle size
npm run build -- --mode analyze

# Custom base path
npm run build -- --base /crow/
```

### Browser Support
- Chrome 88+
- Firefox 85+
- Safari 14+
- Edge 88+
- Modern mobile browsers

## 🔧 Customization

### Adding New Agent Types
1. Update `nodeTypes` in `NodePalette.jsx`
2. Add icon and color in `flowStore.js`
3. Create configuration form in `PropertiesPanel.jsx`
4. Add validation rules

### Custom Themes
```css
/* Override CSS custom properties */
:root {
  --primary: #your-color;
  --background: #your-bg;
  /* ... other properties */
}
```

### Plugin System
The frontend supports plugins via:
- Dynamic component loading
- Custom node renderers
- External configuration providers
- Custom toolbar actions

## 📊 Performance Optimization

### Bundle Optimization
- Code splitting with dynamic imports
- Tree shaking for unused code
- Lazy loading of heavy components
- Optimized asset delivery

### Runtime Performance
- Virtual scrolling for large flows
- Memoized component rendering
- Efficient state updates
- WebSocket message batching

### Memory Management
- Automatic log buffer cleanup
- Component unmounting cleanup
- WebSocket connection pooling
- Image and asset caching

## 🚀 Production Deployment

### Build Configuration
```bash
# Environment-specific builds
npm run build:staging
npm run build:production

# Docker deployment
FROM node:18-alpine
WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production
COPY . .
RUN npm run build
EXPOSE 3000
CMD ["npm", "run", "preview"]
```

### CDN Deployment
- Static asset optimization
- Gzip compression
- Cache headers configuration
- Progressive web app features

## 🆘 Troubleshooting

### Common Issues
1. **WebSocket Connection Fails**: Check backend is running on port 8000
2. **Nodes Not Draggable**: Ensure React Flow is properly imported
3. **Save/Load Issues**: Verify API endpoints are accessible
4. **Performance Issues**: Check browser dev tools for memory leaks

### Debug Mode
```javascript
// Enable debug logging
localStorage.setItem('crow-debug', 'true');

// Inspect component state
window.crowStore = useFlowStore.getState();
```

### Browser Dev Tools
- **Console**: Check for JavaScript errors
- **Network**: Monitor API calls and WebSocket
- **Performance**: Profile rendering and memory usage
- **Sources**: Debug with breakpoints

---

**The CROW Frontend - Design Intelligence Visually** 🎨
