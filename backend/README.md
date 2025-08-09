# CROW Backend - AI Agent Orchestration Engine

The CROW backend is a high-performance FastAPI application that serves as the core execution engine for multi-agent workflows. It provides REST APIs for flow management, real-time execution monitoring, and integrates with various AI services and databases.

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        CROW Backend                             │
├─────────────────────────────────────────────────────────────────┤
│  FastAPI Application (main.py)                                 │
├─────────────────┬─────────────────┬─────────────────┬───────────┤
│ Flow Management │ Execution Engine│ Agent Runtime   │ Storage   │
│                 │                 │                 │           │
│ • Generate      │ • Run Flows     │ • LLM Agents    │ • SQLite  │
│ • Validate      │ • Monitor       │ • HTTP Agents   │ • Files   │
│ • Save/Load     │ • Cancel        │ • Tool Agents   │ • Chroma  │
│ • Import/Export │ • Log Stream    │ • Vector Agents │ • Memory  │
└─────────────────┴─────────────────┴─────────────────┴───────────┘
```

## 🚀 Key Features

### Flow Management
- **AI-Powered Generation**: Create flows from natural language requirements
- **Comprehensive Validation**: Multi-layer validation with domain-specific checks
- **Persistent Storage**: JSON-based flow storage with metadata tracking
- **Import/Export**: Share flows across environments
- **Version Control**: Track flow changes and modifications

### Execution Engine
- **Asynchronous Processing**: Non-blocking flow execution with async/await
- **Real-time Monitoring**: WebSocket-based live status updates
- **Error Handling**: Graceful failure recovery and error reporting
- **Cancellation Support**: Stop running flows at any time
- **Resource Management**: Efficient memory and connection handling

### Agent Types
- **LLM Agents**: Integration with various language models (OpenAI, Ollama, etc.)
- **HTTP Agents**: External API integration with configurable headers/auth
- **Tool Agents**: Shell command execution with security controls
- **Vector Agents**: ChromaDB and in-memory vector database support
- **MCP Agents**: Model Context Protocol for advanced AI interactions
- **ACP Agents**: Agent Communication Protocol for inter-agent messaging

## 📡 API Endpoints

### Flow Management
```http
GET    /flows                    # List all saved flows
GET    /flows/active            # Get currently active flow
POST   /flows/active?name=X     # Set active flow by name
GET    /flows/{name}            # Get specific flow by name
POST   /flows/save              # Save flow with metadata
POST   /flows/rename            # Rename existing flow
POST   /flows/import            # Import flow from JSON
GET    /flows/export            # Export current flow
POST   /flows/generate          # Generate flow from requirements
POST   /flows/validate          # Validate flow structure
```

### Flow Execution
```http
POST   /runFlow                 # Execute complete flow
POST   /runAgent                # Execute single agent
POST   /stop/{runId}            # Cancel running flow
GET    /runs                    # List all runs
GET    /runs/{runId}            # Get run status
GET    /runs/{runId}/logs       # Get run logs
```

### Real-time Communication
```http
WS     /ws/logs                 # WebSocket for live log streaming
```

### Specialized Services
```http
# Vector Database
POST   /vectors/upsert          # Store vectors
POST   /vectors/query           # Query vectors
GET    /vectors/health          # Vector DB status

# Agent Communication Protocol (ACP)
POST   /acp/register/{agent}    # Register agent
POST   /acp/send/{agent}        # Send message to agent
GET    /acp/inbox/{agent}       # Get agent messages

# Model Context Protocol (MCP)
GET    /mcp/{sid}               # Get session data
POST   /mcp/{sid}/persona       # Set agent persona
POST   /mcp/{sid}/memory/{key}  # Store memory
POST   /mcp/{sid}/vars/{key}    # Set variables
```

## 🛠️ Installation & Setup

### Requirements
- Python 3.9+
- FastAPI 0.115.0+
- SQLite (included)
- Optional: ChromaDB for vector storage

### Quick Start
```bash
# Clone and navigate
cd crow/backend

# Install dependencies
pip install -r requirements.txt

# Start development server
uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# Or for production
uvicorn main:app --host 0.0.0.0 --port 8000
```

### Environment Configuration
```bash
# Optional: Vector database configuration
export CROW_CHROMA_PATH="/path/to/chroma/db"
export CROW_CHROMA_COLLECTION="crow_vectors"

# LLM Configuration (if using external APIs)
export OPENAI_API_KEY="your_openai_key"
export ANTHROPIC_API_KEY="your_anthropic_key"
```

## 📁 Core Components

### main.py
The FastAPI application with all endpoint definitions, middleware setup, and application lifecycle management.

### flow_engine.py
The core execution engine that:
- Orchestrates agent execution
- Manages flow state and transitions
- Handles asynchronous operations
- Provides real-time status updates

### flow_generator.py
AI-powered flow generation service that:
- Analyzes natural language requirements
- Creates appropriate agent configurations
- Generates flow structure with proper connections
- Validates generated flows

### schemas.py
Pydantic data models defining:
- Flow, Node, and Edge structures
- API request/response schemas
- Validation rules and constraints
- Type definitions for all data

### llm_client.py
LLM integration layer supporting:
- Multiple LLM providers (OpenAI, Ollama, Anthropic)
- Configurable parameters (temperature, max_tokens)
- Error handling and retry logic
- Request/response logging

## 🔧 Configuration

### Flow Storage
- **Location**: `./flows/` directory
- **Active Flow**: `./flows/active_flow.json`
- **Named Flows**: `./flows/named/*.json`
- **Format**: JSON with metadata

### Database
- **Run History**: SQLite database in `./data/runs.db`
- **Logs**: Structured logs in `./logs/` directory
- **Automatic Migration**: Schema updates handled automatically

### Agent Configuration
Each agent type supports specific configuration options:

```python
# LLM Agent Example
{
    "provider": "ollama",        # or "openai", "anthropic"
    "model": "llama2",
    "temperature": 0.7,
    "max_tokens": 1000,
    "system": "You are a helpful assistant",
    "prompt": "Process: {input}"
}

# HTTP Agent Example
{
    "url": "https://api.example.com/endpoint",
    "method": "POST",
    "headers": {"Content-Type": "application/json"},
    "timeout": 30
}

# Tool Agent Example
{
    "command": "python script.py",
    "timeout": 60,
    "shell": true,
    "cwd": "/path/to/working/dir"
}
```

## 📊 Monitoring & Logging

### Real-time Logs
- WebSocket streaming at `/ws/logs`
- Structured JSON log format
- Automatic client connection management
- Heartbeat/keepalive support

### Persistent Storage
- SQLite database for run history
- File-based logs for detailed debugging
- Configurable log retention
- Log rotation and cleanup

### Metrics
- Run success/failure rates
- Agent execution times
- Flow completion statistics
- Resource usage tracking

## 🔒 Security Considerations

### Input Validation
- Pydantic schemas for all inputs
- SQL injection prevention
- Path traversal protection
- File upload restrictions

### Execution Safety
- Tool agent sandboxing
- Command injection prevention
- Resource limits and timeouts
- Error message sanitization

### Network Security
- CORS configuration for development
- Rate limiting (recommended for production)
- Authentication middleware (extensible)
- SSL/TLS support

## 🧪 Testing

### Unit Tests
```bash
# Run all tests
python -m pytest

# Run with coverage
python -m pytest --cov=. --cov-report=html
```

### Integration Tests
```bash
# Test API endpoints
python -m pytest tests/test_api.py

# Test flow execution
python -m pytest tests/test_flows.py
```

### Load Testing
```bash
# Using locust or similar tools
locust -f tests/load_test.py --host=http://localhost:8000
```

## 🚀 Performance Optimization

### Async Operations
- All I/O operations use async/await
- Connection pooling for external services
- Non-blocking WebSocket handling
- Efficient memory management

### Caching
- In-memory flow caching
- LLM response caching (optional)
- Vector similarity caching
- Configuration caching

### Resource Management
- Connection limits for external APIs
- Timeout management
- Memory usage monitoring
- Graceful degradation

## 🔌 Extensions

### Custom Agents
Create custom agent types by:
1. Adding agent logic to `flow_engine.py`
2. Defining configuration schema in `schemas.py`
3. Adding validation rules
4. Implementing execution logic

### External Integrations
- Database connections (PostgreSQL, MongoDB)
- Message queues (Redis, RabbitMQ)
- Cloud services (AWS, GCP, Azure)
- Custom protocols and APIs

### Plugins
- Authentication providers
- Custom validation rules
- Monitoring integrations
- Storage backends

## 📈 Production Deployment

### Docker
```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Environment Setup
```bash
# Production configuration
export ENVIRONMENT=production
export LOG_LEVEL=info
export WORKERS=4

# Start with multiple workers
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker
```

### Health Checks
- `/health` endpoint for load balancer
- Database connectivity checks
- External service health monitoring
- Resource utilization metrics

## 🆘 Troubleshooting

### Common Issues
1. **Port conflicts**: Change port in uvicorn command
2. **Database locks**: Ensure proper connection cleanup
3. **Memory issues**: Monitor agent execution limits
4. **LLM timeouts**: Adjust timeout configurations

### Debug Mode
```bash
# Enable debug logging
export LOG_LEVEL=debug
uvicorn main:app --reload --log-level debug
```

### Log Analysis
```bash
# View recent logs
tail -f logs/crow_backend.log

# Search for errors
grep -i error logs/*.log

# Monitor WebSocket connections
grep -i websocket logs/*.log
```

---

**The CROW Backend - Where Intelligence Meets Orchestration** 🏗️