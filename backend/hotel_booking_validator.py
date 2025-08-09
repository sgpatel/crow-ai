"""
Hotel Booking Flow Validation Guide
===================================

This module provides specialized validation for hotel booking workflows
with domain-specific checks and recommendations.
"""

import json
import requests
from typing import Dict, List, Any, Tuple
from schemas import Flow, ValidateFlowRequest

class HotelBookingValidator:
    """Specialized validator for hotel booking flows"""
    
    def __init__(self, api_base_url: str = "http://localhost:8000"):
        self.api_base_url = api_base_url
        
        # Required agents for a complete hotel booking flow
        self.required_agents = {
            'request_handler': {
                'keywords': ['request', 'input', 'trigger', 'handler'],
                'description': 'Handles initial customer requests'
            },
            'request_parser': {
                'keywords': ['parser', 'extract', 'analyze', 'structure'],
                'description': 'Parses customer requirements (destination, dates, budget)'
            },
            'hotel_search': {
                'keywords': ['search', 'find', 'lookup', 'discover'],
                'description': 'Searches available hotels based on criteria'
            },
            'options_presenter': {
                'keywords': ['present', 'display', 'show', 'options'],
                'description': 'Presents hotel options to customers'
            },
            'selection_handler': {
                'keywords': ['selection', 'choice', 'pick', 'choose'],
                'description': 'Processes customer hotel selection'
            },
            'booking_agent': {
                'keywords': ['booking', 'reserve', 'reservation', 'confirm'],
                'description': 'Creates hotel reservations'
            },
            'payment_processor': {
                'keywords': ['payment', 'pay', 'charge', 'transaction'],
                'description': 'Processes payment transactions'
            },
            'confirmation_sender': {
                'keywords': ['confirmation', 'receipt', 'voucher', 'email'],
                'description': 'Sends booking confirmations'
            }
        }
    
    def validate_hotel_booking_flow(self, flow_json: Dict[str, Any]) -> Dict[str, Any]:
        """
        Comprehensive validation of hotel booking flow
        
        Args:
            flow_json: The flow JSON to validate
            
        Returns:
            Detailed validation results with hotel-specific checks
        """
        results = {
            'overall_status': 'unknown',
            'basic_validation': {},
            'hotel_specific_validation': {},
            'recommendations': [],
            'completeness_score': 0,
            'agent_coverage': {}
        }
        
        try:
            # 1. Basic structural validation using API
            basic_results = self._validate_basic_structure(flow_json)
            results['basic_validation'] = basic_results
            
            # 2. Hotel-specific validation
            hotel_results = self._validate_hotel_specifics(flow_json)
            results['hotel_specific_validation'] = hotel_results
            
            # 3. Agent coverage analysis
            coverage = self._analyze_agent_coverage(flow_json)
            results['agent_coverage'] = coverage
            
            # 4. Generate completeness score
            results['completeness_score'] = self._calculate_completeness_score(coverage, basic_results)
            
            # 5. Generate recommendations
            results['recommendations'] = self._generate_recommendations(
                basic_results, hotel_results, coverage
            )
            
            # 6. Determine overall status
            results['overall_status'] = self._determine_overall_status(
                basic_results, hotel_results, results['completeness_score']
            )
            
        except Exception as e:
            results['overall_status'] = 'error'
            results['error'] = str(e)
        
        return results
    
    def _validate_basic_structure(self, flow_json: Dict[str, Any]) -> Dict[str, Any]:
        """Use the API to validate basic flow structure"""
        try:
            validation_request = {
                'flow': flow_json,
                'strict_mode': True
            }
            
            response = requests.post(
                f'{self.api_base_url}/flows/validate',
                json=validation_request,
                timeout=10
            )
            
            if response.status_code == 200:
                return response.json()['validation']
            else:
                return {
                    'valid': False,
                    'errors': [f'API validation failed: {response.status_code}'],
                    'structure_analysis': {}
                }
                
        except Exception as e:
            return {
                'valid': False,
                'errors': [f'Validation request failed: {str(e)}'],
                'structure_analysis': {}
            }
    
    def _validate_hotel_specifics(self, flow_json: Dict[str, Any]) -> Dict[str, Any]:
        """Validate hotel booking specific requirements"""
        results = {
            'has_date_handling': False,
            'has_budget_processing': False,
            'has_guest_info_collection': False,
            'has_hotel_criteria': False,
            'has_availability_check': False,
            'payment_security_mentions': False,
            'confirmation_completeness': False,
            'issues': []
        }
        
        flow_text = json.dumps(flow_json).lower()
        
        # Check for date handling
        date_keywords = ['date', 'check-in', 'check-out', 'arrival', 'departure', 'stay']
        if any(keyword in flow_text for keyword in date_keywords):
            results['has_date_handling'] = True
        else:
            results['issues'].append('Missing date handling (check-in/check-out dates)')
        
        # Check for budget processing
        budget_keywords = ['budget', 'price', 'cost', 'rate', 'money', '$', 'payment']
        if any(keyword in flow_text for keyword in budget_keywords):
            results['has_budget_processing'] = True
        else:
            results['issues'].append('Missing budget/pricing considerations')
        
        # Check for guest information
        guest_keywords = ['guest', 'visitor', 'traveler', 'customer', 'person', 'occupant']
        if any(keyword in flow_text for keyword in guest_keywords):
            results['has_guest_info_collection'] = True
        else:
            results['issues'].append('Missing guest information collection')
        
        # Check for hotel-specific criteria
        hotel_keywords = ['hotel', 'room', 'accommodation', 'lodging', 'property']
        if any(keyword in flow_text for keyword in hotel_keywords):
            results['has_hotel_criteria'] = True
        
        # Check for availability
        availability_keywords = ['available', 'vacancy', 'booking', 'reserve', 'confirm']
        if any(keyword in flow_text for keyword in availability_keywords):
            results['has_availability_check'] = True
        
        # Check payment security
        security_keywords = ['secure', 'encryption', 'ssl', 'pci', 'safe', 'protected']
        if any(keyword in flow_text for keyword in security_keywords):
            results['payment_security_mentions'] = True
        
        # Check confirmation completeness
        confirmation_keywords = ['confirmation', 'receipt', 'voucher', 'booking reference']
        if any(keyword in flow_text for keyword in confirmation_keywords):
            results['confirmation_completeness'] = True
        
        return results
    
    def _analyze_agent_coverage(self, flow_json: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze which required agents are present"""
        coverage = {}
        nodes = flow_json.get('nodes', [])
        
        for agent_type, agent_info in self.required_agents.items():
            coverage[agent_type] = {
                'present': False,
                'confidence': 0,
                'matched_nodes': [],
                'description': agent_info['description']
            }
            
            # Check each node for agent type match
            for node in nodes:
                node_text = json.dumps(node).lower()
                matches = sum(1 for keyword in agent_info['keywords'] if keyword in node_text)
                
                if matches > 0:
                    confidence = matches / len(agent_info['keywords'])
                    if confidence > coverage[agent_type]['confidence']:
                        coverage[agent_type] = {
                            'present': True,
                            'confidence': confidence,
                            'matched_nodes': [node.get('id', 'unknown')],
                            'description': agent_info['description']
                        }
        
        return coverage
    
    def _calculate_completeness_score(self, coverage: Dict[str, Any], basic_results: Dict[str, Any]) -> int:
        """Calculate completeness score (0-100)"""
        # Base score from agent coverage
        present_agents = sum(1 for agent_info in coverage.values() if agent_info['present'])
        agent_score = (present_agents / len(self.required_agents)) * 70
        
        # Bonus for valid basic structure
        structure_score = 20 if basic_results.get('valid', False) else 0
        
        # Bonus for no critical errors
        error_penalty = min(len(basic_results.get('errors', [])) * 5, 10)
        
        return max(0, min(100, int(agent_score + structure_score - error_penalty)))
    
    def _generate_recommendations(
        self, 
        basic_results: Dict[str, Any], 
        hotel_results: Dict[str, Any], 
        coverage: Dict[str, Any]
    ) -> List[str]:
        """Generate actionable recommendations"""
        recommendations = []
        
        # Basic structure recommendations
        if not basic_results.get('valid', False):
            recommendations.append('Fix structural issues: ' + ', '.join(basic_results.get('errors', [])))
        
        # Missing agent recommendations
        missing_agents = [
            agent_type for agent_type, info in coverage.items() 
            if not info['present']
        ]
        
        if missing_agents:
            recommendations.append(f'Add missing agents: {", ".join(missing_agents)}')
        
        # Hotel-specific recommendations
        for issue in hotel_results.get('issues', []):
            recommendations.append(f'Hotel booking requirement: {issue}')
        
        # Performance recommendations
        node_count = basic_results.get('node_count', 0)
        if node_count > 10:
            recommendations.append('Consider breaking large flow into smaller, focused workflows')
        elif node_count < 4:
            recommendations.append('Flow might be too simple for comprehensive hotel booking')
        
        # Security recommendations
        if not hotel_results.get('payment_security_mentions', False):
            recommendations.append('Add security considerations for payment processing')
        
        return recommendations
    
    def _determine_overall_status(
        self, 
        basic_results: Dict[str, Any], 
        hotel_results: Dict[str, Any], 
        completeness_score: int
    ) -> str:
        """Determine overall validation status"""
        if not basic_results.get('valid', False):
            return 'invalid_structure'
        elif completeness_score >= 80:
            return 'excellent'
        elif completeness_score >= 60:
            return 'good'
        elif completeness_score >= 40:
            return 'acceptable'
        else:
            return 'needs_improvement'


def validate_hotel_booking_json_file(file_path: str) -> Dict[str, Any]:
    """
    Validate a hotel booking JSON file
    
    Args:
        file_path: Path to the JSON file
        
    Returns:
        Validation results
    """
    validator = HotelBookingValidator()
    
    try:
        with open(file_path, 'r') as f:
            flow_json = json.load(f)
        
        return validator.validate_hotel_booking_flow(flow_json)
        
    except FileNotFoundError:
        return {
            'overall_status': 'error',
            'error': f'File not found: {file_path}'
        }
    except json.JSONDecodeError as e:
        return {
            'overall_status': 'error',
            'error': f'Invalid JSON: {str(e)}'
        }


def print_validation_report(results: Dict[str, Any]):
    """Print a formatted validation report"""
    status_emojis = {
        'excellent': '🌟',
        'good': '✅',
        'acceptable': '⚠️',
        'needs_improvement': '🔧',
        'invalid_structure': '❌',
        'error': '💥'
    }
    
    status = results.get('overall_status', 'unknown')
    emoji = status_emojis.get(status, '❓')
    
    print(f'\n{emoji} HOTEL BOOKING FLOW VALIDATION REPORT')
    print('=' * 50)
    print(f'Overall Status: {status.upper().replace("_", " ")}')
    print(f'Completeness Score: {results.get("completeness_score", 0)}/100')
    
    # Agent coverage
    coverage = results.get('agent_coverage', {})
    present = sum(1 for info in coverage.values() if info['present'])
    total = len(coverage)
    print(f'Agent Coverage: {present}/{total} required agents')
    
    # Basic validation
    basic = results.get('basic_validation', {})
    if basic:
        print(f'Structure Valid: {"Yes" if basic.get("valid") else "No"}')
        print(f'Nodes/Edges: {basic.get("node_count", 0)}/{basic.get("edge_count", 0)}')
    
    # Recommendations
    recommendations = results.get('recommendations', [])
    if recommendations:
        print('\n📋 RECOMMENDATIONS:')
        for i, rec in enumerate(recommendations, 1):
            print(f'   {i}. {rec}')
    
    # Agent coverage details
    print('\n🤖 AGENT COVERAGE ANALYSIS:')
    for agent_type, info in coverage.items():
        status_icon = '✅' if info['present'] else '❌'
        confidence = f"({info['confidence']:.1%} match)" if info['present'] else ''
        print(f'   {status_icon} {agent_type.replace("_", " ").title()} {confidence}')
    
    print('\n' + '=' * 50)


if __name__ == '__main__':
    # Example usage
    import sys
    
    if len(sys.argv) > 1:
        file_path = sys.argv[1]
        results = validate_hotel_booking_json_file(file_path)
        print_validation_report(results)
    else:
        print('Usage: python hotel_booking_validator.py <flow_file.json>')
