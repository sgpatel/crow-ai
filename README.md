# CROW - AI Agent Orchestration Platform

CROW is a comprehensive AI agent orchestration platform that enables the creation, management, and execution of complex multi-agent workflows. The platform consists of a FastAPI backend for flow execution and a React frontend for visual flow design.

## 🌟 Key Features

- **Visual Flow Designer**: Drag-and-drop interface for creating agent workflows
- **AI-Powered Flow Generation**: Generate flows from natural language requirements
- **Multi-Agent Orchestration**: Coordinate multiple AI agents in complex workflows
- **Real-time Execution Monitoring**: Live logs and status updates via WebSocket
- **Extensible Agent Types**: Support for LLM, HTTP, Vector DB, MCP, and custom agents
- **Flow Validation**: Comprehensive validation system with domain-specific checks
- **Persistent Storage**: Save, load, and share flows with built-in flow management
- **Chat-Based Flow Building**: Interactive flow creation through natural language

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │    Backend      │    │   External      │
│   (React)       │◄──►│   (FastAPI)     │◄──►│   Services      │
│                 │    │                 │    │                 │
│ • Flow Canvas   │    │ • Flow Engine   │    │ • LLM APIs      │
│ • Node Palette  │    │ • Agent Runtime │    │ • Vector DBs    │
│ • Properties    │    │ • Flow Storage  │    │ • HTTP APIs     │
│ • Log Viewer    │    │ • WebSocket     │    │ • MCP Servers   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## 🚀 Quick Start

### Prerequisites

- Node.js 18+ (for frontend)
- Python 3.9+ (for backend)
- Optional: ChromaDB for vector storage

### Backend Setup

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

## 📁 Project Structure

```
crow/
├── backend/                # FastAPI backend
│   ├── main.py            # Main FastAPI application
│   ├── flow_engine.py     # Flow execution engine
│   ├── flow_generator.py  # AI-powered flow generation
│   ├── schemas.py         # Pydantic data models
│   ├── llm_client.py     # LLM integration
│   ├── mcp_acp_vector.py # MCP/ACP/Vector DB support
│   ├── flows/            # Flow storage directory
│   ├── data/             # SQLite database and logs
│   └── requirements.txt  # Python dependencies
├── frontend/              # React frontend
│   ├── src/
│   │   ├── App.jsx       # Main application
│   │   ├── components/   # React components
│   │   │   ├── FlowCanvas.jsx      # Flow visualization
│   │   │   ├── NodePalette.jsx     # Agent type palette
│   │   │   ├── PropertiesPanel.jsx # Node configuration
│   │   │   ├── LogPanel.jsx        # Execution logs
│   │   │   └── Toolbar.jsx         # Main toolbar
│   │   ├── store/        # Zustand state management
│   │   └── utils/        # Utility functions
│   ├── package.json      # Node.js dependencies
│   └── vite.config.js    # Vite configuration
└── README.md             # This file
```

## 🎯 Core Concepts

### Flows
A flow is a directed graph of agents (nodes) connected by edges that define the execution order and data flow. Each flow has:
- **Nodes**: Individual agents that perform specific tasks
- **Edges**: Connections that define execution flow and data passing
- **Configuration**: Global flow settings and variables

### Agents
Agents are the fundamental building blocks that perform specific tasks:
- **LLM Agents**: Use language models for text processing
- **HTTP Agents**: Make external API calls
- **Tool Agents**: Execute shell commands or scripts  
- **Vector Agents**: Query/update vector databases
- **Trigger Agents**: Start flow execution
- **Condition/Branching**: Control flow logic

### Execution
Flows are executed asynchronously with:
- **Real-time monitoring**: Live status updates and logging
- **Error handling**: Graceful failure recovery
- **Cancellation**: Ability to stop running flows
- **Persistence**: Run history and log storage

## 🔧 Use Cases

See [USECASES.md](./USECASES.md) for detailed examples including:
- Hotel booking automation
- Document processing workflows
- Customer support automation
- Data analysis pipelines
- Content generation systems

## 📚 API Documentation

When running, visit:
- Backend API Docs: `http://localhost:8000/docs`
- Frontend Application: `http://localhost:5173`

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For questions and support:
- Check the documentation in individual component READMEs
- Review use cases and examples
- Open an issue on GitHub

---

**CROW - Orchestrating Intelligence, One Flow at a Time** 🐦‍⬛
