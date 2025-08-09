"""
Flow Generator Service - AI-powered flow creation and validation
"""
import json
import re
import uuid
from typing import Dict, List, Any, Optional, Tuple
from schemas import Flow, Node, Edge, NodeData, GenerateFlowRequest, ValidateFlowRequest, GenerateFlowResponse

class FlowGenerator:
    """Generate flows based on natural language requirements"""
    
    def __init__(self):
        self.common_agent_types = {
            "input": {"label": "Input Handler", "description": "Handles user input and requests"},
            "parser": {"label": "Request Parser", "description": "Parses and validates incoming requests"},
            "search": {"label": "Search Agent", "description": "Searches for relevant information or options"},
            "presenter": {"label": "Options Presenter", "description": "Presents options to users in an appealing format"},
            "selection": {"label": "Selection Handler", "description": "Processes user selections and choices"},
            "booking": {"label": "Booking Agent", "description": "Handles reservation and booking operations"},
            "payment": {"label": "Payment Processor", "description": "Processes payments and financial transactions"},
            "confirmation": {"label": "Confirmation Sender", "description": "Sends confirmations and receipts"},
            "notification": {"label": "Notification Agent", "description": "Sends notifications and updates"},
            "validation": {"label": "Data Validator", "description": "Validates data integrity and business rules"},
            "analytics": {"label": "Analytics Agent", "description": "Tracks and analyzes user behavior"},
            "support": {"label": "Support Agent", "description": "Provides customer support and assistance"}
        }
    
    def generate_flow(self, request: GenerateFlowRequest) -> GenerateFlowResponse:
        """Generate a complete flow based on requirements"""
        try:
            # Analyze requirements
            analysis = self._analyze_requirements(request.requirements)
            
            # Generate flow structure
            flow_name = request.flow_name or self._generate_flow_name(analysis)
            
            # Create agents based on analysis
            agents = self._create_agents(analysis, request)
            
            # Generate nodes
            nodes = []
            positions = self._calculate_positions(len(agents))
            
            for i, (agent_id, agent_config) in enumerate(agents.items()):
                # Determine node type based on agent configuration
                node_type = agent_config.get("type", "agent")
                if node_type == "input":
                    react_flow_type = "input"
                else:
                    react_flow_type = "agent"  # Frontend expects "agent" type for all non-input nodes
                
                node = Node(
                    id=agent_id,
                    type=react_flow_type,
                    position=positions[i],
                    data=NodeData(
                        id=agent_id,
                        label=agent_config["label"],
                        typeId=agent_config.get("typeId", "llm"),
                        emoji=agent_config.get("emoji", "⚙️"),
                        type=agent_config["label"],  # Frontend expects this for display
                        flowName="default",
                        config=agent_config.get("config", {})
                    )
                )
                nodes.append(node)
            
            # Generate edges (sequential flow by default)
            edges = self._create_edges(agents)
            
            # Create flow
            flow = Flow(
                name=flow_name,
                description=self._generate_description(analysis, request),
                nodes=nodes,
                edges=edges
            )
            
            # Validate the generated flow
            validation_results = self.validate_flow(ValidateFlowRequest(flow=flow, strict_mode=False))
            
            return GenerateFlowResponse(
                success=True,
                flow=flow,
                validation_results=validation_results,
                warnings=self._generate_warnings(analysis),
                suggestions=self._generate_suggestions(analysis, request)
            )
            
        except Exception as e:
            return GenerateFlowResponse(
                success=False,
                errors=[f"Flow generation failed: {str(e)}"]
            )
    
    def validate_flow(self, request: ValidateFlowRequest) -> Dict[str, Any]:
        """Validate a flow structure and return detailed results"""
        flow = request.flow
        strict = request.strict_mode
        
        results = {
            "valid": True,
            "node_count": len(flow.nodes),
            "edge_count": len(flow.edges),
            "errors": [],
            "warnings": [],
            "structure_analysis": {}
        }
        
        # Basic validation
        node_ids = {node.id for node in flow.nodes}
        
        # Check for duplicate node IDs
        if len(node_ids) != len(flow.nodes):
            results["errors"].append("Duplicate node IDs found")
            results["valid"] = False
        
        # Validate edges
        for edge in flow.edges:
            if edge.source not in node_ids:
                results["errors"].append(f"Edge {edge.id}: source node '{edge.source}' not found")
                results["valid"] = False
            if edge.target not in node_ids:
                results["errors"].append(f"Edge {edge.id}: target node '{edge.target}' not found")
                results["valid"] = False
        
        # Check node data integrity
        for node in flow.nodes:
            if not node.data.id:
                results["errors"].append(f"Node {node.id}: missing data.id field")
                results["valid"] = False
            elif node.data.id != node.id:
                results["warnings"].append(f"Node {node.id}: data.id doesn't match node.id")
            
            if not node.data.label:
                results["warnings"].append(f"Node {node.id}: missing label")
        
        # Structural analysis
        results["structure_analysis"] = self._analyze_flow_structure(flow)
        
        # Strict mode checks
        if strict:
            results.update(self._strict_validation_checks(flow))
        
        return results
    
    def _analyze_requirements(self, requirements: str) -> Dict[str, Any]:
        """Analyze natural language requirements to extract key information"""
        req_lower = requirements.lower()
        
        analysis = {
            "domain": "general",
            "has_payment": any(word in req_lower for word in ["payment", "pay", "money", "charge", "bill", "cost"]),
            "has_booking": any(word in req_lower for word in ["book", "reserve", "appointment", "schedule"]),
            "has_search": any(word in req_lower for word in ["search", "find", "look", "browse", "discover"]),
            "has_selection": any(word in req_lower for word in ["select", "choose", "pick", "option"]),
            "has_confirmation": any(word in req_lower for word in ["confirm", "verify", "receipt", "email"]),
            "has_notification": any(word in req_lower for word in ["notify", "alert", "message", "sms"]),
            "is_ecommerce": any(word in req_lower for word in ["shop", "buy", "purchase", "cart", "order"]),
            "is_travel": any(word in req_lower for word in ["hotel", "flight", "travel", "trip", "vacation"]),
            "is_support": any(word in req_lower for word in ["support", "help", "assist", "customer service"]),
            "complexity": "medium"
        }
        
        # Determine domain
        if analysis["is_travel"]:
            analysis["domain"] = "travel"
        elif analysis["is_ecommerce"]:
            analysis["domain"] = "ecommerce"
        elif analysis["is_support"]:
            analysis["domain"] = "support"
        
        # Determine complexity
        feature_count = sum([analysis["has_payment"], analysis["has_booking"], 
                           analysis["has_search"], analysis["has_selection"]])
        if feature_count >= 4:
            analysis["complexity"] = "high"
        elif feature_count <= 2:
            analysis["complexity"] = "low"
        
        return analysis
    
    def _create_agents(self, analysis: Dict[str, Any], request: GenerateFlowRequest) -> Dict[str, Dict[str, Any]]:
        """Create agent configurations based on analysis"""
        agents = {}
        
        # Frontend node type mappings (from flowStore.js)
        node_type_mapping = {
            'trigger': {'emoji': '🟢', 'label': 'Trigger', 'type': 'input'},
            'llm': {'emoji': '🧠', 'label': 'LLM', 'type': 'agent'},
            'http': {'emoji': '🌐', 'label': 'HTTP', 'type': 'agent'},
            'tool': {'emoji': '🛠️', 'label': 'Tool', 'type': 'agent'},
            'vector_query': {'emoji': '🧭', 'label': 'Vector Query', 'type': 'agent'},
            'coding': {'emoji': '💻', 'label': 'Coding', 'type': 'agent'},
            'qa': {'emoji': '🤖', 'label': 'QA Automation', 'type': 'agent'},
            'review': {'emoji': '🔎', 'label': 'Feature Review', 'type': 'agent'}
        }
        
        # Always start with input handler
        agents["trigger-1"] = {
            "label": "Request Handler",
            "type": "input",
            "typeId": "trigger",
            "emoji": "🟢",
            "config": {
                "triggerType": "manual",
                "description": "Handles incoming user requests"
            }
        }
        
        # Add parser for complex flows
        if analysis["complexity"] in ["medium", "high"]:
            agents["llm-request-parser"] = {
                "label": "Request Parser",
                "type": "agent",
                "typeId": "llm",
                "emoji": "🧠",
                "config": {
                    "provider": "ollama",
                    "model": "gemma3n:e4b",
                    "system": "You are a request parser. Extract and structure key information from user requests.",
                    "prompt": "Parse the following request: {trigger-1}\n\nExtract key details and structure them for processing.",
                    "temperature": 0.2
                }
            }
        
        # Add search agent if needed
        if analysis["has_search"]:
            agents["llm-search-agent"] = {
                "label": f"{analysis['domain'].title()} Search Agent",
                "type": "agent",
                "typeId": "llm",
                "emoji": "🧠",
                "config": {
                    "provider": "ollama",
                    "model": "gemma3n:e4b",
                    "system": f"You are a search specialist for {analysis['domain']} domain. Find relevant options based on user criteria.",
                    "prompt": "Search for options based on: {llm-request-parser}\n\nProvide relevant results with details.",
                    "temperature": 0.3
                }
            }
        
        # Add options presenter
        if analysis["has_search"] or analysis["has_selection"]:
            agents["llm-options-presenter"] = {
                "label": "Options Presenter",
                "type": "agent",
                "typeId": "llm",
                "emoji": "🧠",
                "config": {
                    "provider": "ollama",
                    "model": "gemma3n:e4b",
                    "system": "You are an options presenter. Present choices to users in an appealing, easy-to-compare format.",
                    "prompt": "Present these options to the user: {llm-search-agent}\n\nMake it engaging and easy to compare.",
                    "temperature": 0.4
                }
            }
        
        # Add selection handler
        if analysis["has_selection"]:
            agents["llm-selection-handler"] = {
                "label": "Selection Handler",
                "type": "agent",
                "typeId": "llm",
                "emoji": "🧠",
                "config": {
                    "provider": "ollama",
                    "model": "gemma3n:e4b",
                    "system": "You are a selection handler. Process user choices and gather additional requirements.",
                    "prompt": "Process user selection: {input}\nAvailable options: {llm-options-presenter}\n\nConfirm choice and gather additional details.",
                    "temperature": 0.3
                }
            }
        
        # Add booking agent if needed
        if analysis["has_booking"]:
            agents["llm-booking-agent"] = {
                "label": f"{analysis['domain'].title()} Booking Agent",
                "type": "agent",
                "typeId": "llm",
                "emoji": "🧠",
                "config": {
                    "provider": "ollama",
                    "model": "gemma3n:e4b",
                    "system": "You are a booking specialist. Execute reservations and generate booking confirmations.",
                    "prompt": "Execute booking: {llm-selection-handler}\n\nCreate reservation and provide booking details.",
                    "temperature": 0.1
                }
            }
        
        # Add payment processor if needed
        if analysis["has_payment"] or request.include_payment:
            agents["llm-payment-processor"] = {
                "label": "Payment Processor",
                "type": "agent",
                "typeId": "llm",
                "emoji": "🧠",
                "config": {
                    "provider": "ollama",
                    "model": "gemma3n:e4b",
                    "system": "You are a secure payment processor. Handle financial transactions safely.",
                    "prompt": "Process payment for: {llm-booking-agent}\n\nHandle secure payment processing and generate receipt.",
                    "temperature": 0.1
                }
            }
        
        # Add confirmation sender
        if analysis["has_confirmation"] or request.include_confirmation:
            agents["llm-confirmation-sender"] = {
                "label": "Confirmation Sender",
                "type": "agent",
                "typeId": "llm",
                "emoji": "🧠",
                "config": {
                    "provider": "ollama",
                    "model": "gemma3n:e4b",
                    "system": "You are a confirmation specialist. Send comprehensive confirmations with all necessary details.",
                    "prompt": "Send confirmation for: {llm-payment-processor}\n\nCreate detailed confirmation with all important information.",
                    "temperature": 0.2
                }
            }
        
        return agents
    
    def _create_edges(self, agents: Dict[str, Dict[str, Any]]) -> List[Edge]:
        """Create edges for sequential flow"""
        edges = []
        agent_ids = list(agents.keys())
        
        for i in range(len(agent_ids) - 1):
            edge = Edge(
                id=f"e{i+1}",
                source=agent_ids[i],
                target=agent_ids[i+1],
                sourceHandle=None,
                targetHandle=None
            )
            edges.append(edge)
        
        return edges
    
    def _calculate_positions(self, count: int) -> List[Dict[str, float]]:
        """Calculate node positions for visual layout"""
        positions = []
        x_spacing = 200
        y_base = 100
        
        for i in range(count):
            positions.append({
                "x": 100 + (i * x_spacing),
                "y": y_base
            })
        
        return positions
    
    def _generate_flow_name(self, analysis: Dict[str, Any]) -> str:
        """Generate a descriptive flow name"""
        domain_names = {
            "travel": "Travel Booking Flow",
            "ecommerce": "E-commerce Flow",
            "support": "Support Flow",
            "general": "Multi-Agent Flow"
        }
        return domain_names.get(analysis["domain"], "Generated Flow")
    
    def _generate_description(self, analysis: Dict[str, Any], request: GenerateFlowRequest) -> str:
        """Generate a flow description"""
        features = []
        if analysis["has_search"]:
            features.append("intelligent search")
        if analysis["has_booking"]:
            features.append("booking management")
        if analysis["has_payment"]:
            features.append("payment processing")
        if analysis["has_confirmation"]:
            features.append("confirmation delivery")
        
        feature_str = ", ".join(features) if features else "multi-step processing"
        return f"AI-powered {analysis['domain']} workflow with {feature_str}"
    
    def _analyze_flow_structure(self, flow: Flow) -> Dict[str, Any]:
        """Analyze flow structure for insights"""
        node_types = {}
        for node in flow.nodes:
            node_type = node.data.typeId or "unknown"
            node_types[node_type] = node_types.get(node_type, 0) + 1
        
        # Build adjacency map
        adjacency = {node.id: [] for node in flow.nodes}
        for edge in flow.edges:
            if edge.source in adjacency:
                adjacency[edge.source].append(edge.target)
        
        # Find entry and exit points
        sources = {edge.source for edge in flow.edges}
        targets = {edge.target for edge in flow.edges}
        
        entry_points = [node.id for node in flow.nodes if node.id not in targets]
        exit_points = [node.id for node in flow.nodes if node.id not in sources]
        
        return {
            "node_types": node_types,
            "entry_points": entry_points,
            "exit_points": exit_points,
            "is_linear": len(flow.edges) == len(flow.nodes) - 1,
            "has_cycles": self._detect_cycles(adjacency),
            "max_depth": self._calculate_max_depth(adjacency, entry_points)
        }
    
    def _detect_cycles(self, adjacency: Dict[str, List[str]]) -> bool:
        """Detect if flow has cycles (simplified check)"""
        visited = set()
        rec_stack = set()
        
        def dfs(node):
            if node in rec_stack:
                return True
            if node in visited:
                return False
            
            visited.add(node)
            rec_stack.add(node)
            
            for neighbor in adjacency.get(node, []):
                if dfs(neighbor):
                    return True
            
            rec_stack.remove(node)
            return False
        
        for node in adjacency:
            if node not in visited:
                if dfs(node):
                    return True
        return False
    
    def _calculate_max_depth(self, adjacency: Dict[str, List[str]], entry_points: List[str]) -> int:
        """Calculate maximum depth of flow"""
        if not entry_points:
            return 0
        
        def dfs_depth(node, visited):
            if node in visited:
                return 0
            visited.add(node)
            
            max_child_depth = 0
            for child in adjacency.get(node, []):
                max_child_depth = max(max_child_depth, dfs_depth(child, visited.copy()))
            
            return 1 + max_child_depth
        
        return max(dfs_depth(entry, set()) for entry in entry_points)
    
    def _strict_validation_checks(self, flow: Flow) -> Dict[str, Any]:
        """Additional strict validation checks"""
        additional_checks = {
            "strict_errors": [],
            "strict_warnings": []
        }
        
        # Check for proper LLM configurations
        for node in flow.nodes:
            if node.data.typeId == "llm":
                config = node.data.config
                if not config.get("system"):
                    additional_checks["strict_warnings"].append(f"Node {node.id}: missing system prompt")
                if not config.get("prompt"):
                    additional_checks["strict_warnings"].append(f"Node {node.id}: missing user prompt")
                if not config.get("provider"):
                    additional_checks["strict_errors"].append(f"Node {node.id}: missing LLM provider")
        
        return additional_checks
    
    def _generate_warnings(self, analysis: Dict[str, Any]) -> List[str]:
        """Generate helpful warnings"""
        warnings = []
        
        if analysis["complexity"] == "high":
            warnings.append("High complexity flow detected - consider breaking into smaller flows")
        
        if analysis["has_payment"] and not analysis["has_confirmation"]:
            warnings.append("Payment processing without confirmation may lead to poor user experience")
        
        return warnings
    
    def _generate_suggestions(self, analysis: Dict[str, Any], request: GenerateFlowRequest) -> List[str]:
        """Generate helpful suggestions"""
        suggestions = []
        
        if not analysis["has_confirmation"] and analysis["has_booking"]:
            suggestions.append("Consider adding confirmation step for better user experience")
        
        if analysis["domain"] == "travel" and not analysis["has_notification"]:
            suggestions.append("Consider adding notification agent for travel updates")
        
        if request.agents_count and request.agents_count > 10:
            suggestions.append("Large flows may be harder to maintain - consider modular design")
        
        return suggestions

# Global instance
flow_generator = FlowGenerator()
