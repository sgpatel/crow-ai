"""
Travel Partner Application
A specialized travel booking application that utilizes the Travel Partner Agent Flow
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List
import asyncio
import httpx
import json
import uuid
from datetime import datetime, timedelta
import os
import sqlite3
from pathlib import Path

app = FastAPI(
    title="Travel Partner Application",
    description="AI-powered travel booking platform using intelligent agent flows",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
FLOW_ENGINE_URL = "http://localhost:8000"
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)
DB_PATH = DATA_DIR / "travel_partner.db"
AUDIT_LOG_PATH = DATA_DIR / "audit.log"

# Initialize SQLite database
def init_database():
    """Initialize SQLite database with proper schema"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Bookings table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id TEXT PRIMARY KEY,
            customer_name TEXT NOT NULL,
            customer_email TEXT NOT NULL,
            customer_phone TEXT NOT NULL,
            destination TEXT NOT NULL,
            check_in_date TEXT NOT NULL,
            check_out_date TEXT NOT NULL,
            guests INTEGER NOT NULL,
            budget_max REAL NOT NULL,
            hotel_preferences TEXT,
            transport_needed BOOLEAN,
            special_requests TEXT,
            status TEXT NOT NULL DEFAULT 'processing',
            flow_run_id TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_at TIMESTAMP,
            total_cost REAL DEFAULT 0,
            confirmation_details TEXT
        )
    """)
    
    # Agent execution logs table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS agent_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            booking_id TEXT NOT NULL,
            agent_name TEXT NOT NULL,
            agent_type TEXT NOT NULL,
            status TEXT NOT NULL,
            started_at TIMESTAMP,
            completed_at TIMESTAMP,
            duration_ms INTEGER,
            input_data TEXT,
            output_data TEXT,
            error_details TEXT,
            FOREIGN KEY (booking_id) REFERENCES bookings (id)
        )
    """)
    
    # Audit logs table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            event_type TEXT NOT NULL,
            booking_id TEXT,
            user_ip TEXT,
            user_agent TEXT,
            action TEXT NOT NULL,
            details TEXT,
            success BOOLEAN DEFAULT 1
        )
    """)
    
    # Customer preferences table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customer_preferences (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_email TEXT NOT NULL,
            preference_type TEXT NOT NULL,
            preference_value TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(customer_email, preference_type, preference_value)
        )
    """)
    
    # Payment information table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            booking_id TEXT NOT NULL,
            payment_id TEXT UNIQUE NOT NULL,
            amount REAL NOT NULL,
            currency TEXT DEFAULT 'USD',
            payment_method TEXT NOT NULL,
            payment_status TEXT DEFAULT 'pending',
            transaction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            payment_gateway TEXT,
            gateway_transaction_id TEXT,
            payment_details TEXT,
            refund_amount REAL DEFAULT 0,
            refund_date TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (booking_id) REFERENCES bookings (id)
        )
    """)
    
    # Customer details table (extended customer info)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            first_name TEXT,
            last_name TEXT,
            phone TEXT,
            date_of_birth TEXT,
            nationality TEXT,
            passport_number TEXT,
            address_line1 TEXT,
            address_line2 TEXT,
            city TEXT,
            state TEXT,
            country TEXT,
            postal_code TEXT,
            emergency_contact_name TEXT,
            emergency_contact_phone TEXT,
            dietary_restrictions TEXT,
            accessibility_needs TEXT,
            loyalty_tier TEXT DEFAULT 'standard',
            total_bookings INTEGER DEFAULT 0,
            total_spent REAL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Enhanced audit logs with more details
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS detailed_audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            event_type TEXT NOT NULL,
            event_category TEXT NOT NULL,
            booking_id TEXT,
            customer_email TEXT,
            user_ip TEXT,
            user_agent TEXT,
            session_id TEXT,
            action TEXT NOT NULL,
            resource_type TEXT,
            resource_id TEXT,
            old_values TEXT,
            new_values TEXT,
            details TEXT,
            success BOOLEAN DEFAULT 1,
            error_code TEXT,
            error_message TEXT,
            execution_time_ms INTEGER,
            request_payload TEXT,
            response_payload TEXT
        )
    """)
    
    # Payment audit trail
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS payment_audit (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            payment_id TEXT NOT NULL,
            action TEXT NOT NULL,
            old_status TEXT,
            new_status TEXT,
            amount REAL,
            details TEXT,
            created_by TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Travel insurance table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS travel_insurance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            booking_id TEXT NOT NULL,
            insurance_type TEXT NOT NULL,
            provider TEXT,
            policy_number TEXT,
            coverage_amount REAL,
            premium_amount REAL,
            start_date TEXT,
            end_date TEXT,
            status TEXT DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (booking_id) REFERENCES bookings (id)
        )
    """)
    
    conn.commit()
    conn.close()

def log_audit_event(event_type: str, action: str, booking_id: str = None, details: str = None, success: bool = True, user_ip: str = None):
    """Log audit event to database and file"""
    try:
        # Database logging
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO audit_logs (event_type, booking_id, user_ip, action, details, success)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (event_type, booking_id, user_ip, action, details, success))
        conn.commit()
        conn.close()
        
        # File logging
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "event_type": event_type,
            "booking_id": booking_id,
            "user_ip": user_ip,
            "action": action,
            "details": details,
            "success": success
        }
        
        with open(AUDIT_LOG_PATH, "a") as f:
            f.write(json.dumps(log_entry) + "\n")
            
    except Exception as e:
        print(f"Audit logging error: {e}")

def save_customer_preferences(customer_email: str, preferences: List[str]):
    """Save customer preferences for future personalization"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        for pref in preferences:
            cursor.execute("""
                INSERT OR IGNORE INTO customer_preferences (customer_email, preference_type, preference_value)
                VALUES (?, 'hotel', ?)
            """, (customer_email, pref))
        
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error saving preferences: {e}")

# Pydantic models
class TravelRequest(BaseModel):
    destination: str = Field(..., description="Travel destination")
    check_in_date: str = Field(..., description="Check-in date (YYYY-MM-DD)")
    check_out_date: str = Field(..., description="Check-out date (YYYY-MM-DD)")
    guests: int = Field(..., ge=1, le=20, description="Number of guests")
    budget_max: float = Field(..., gt=0, description="Maximum budget per night")
    hotel_preferences: List[str] = Field(default=[], description="Hotel preferences")
    transport_needed: bool = Field(default=True, description="Need transportation")
    special_requests: str = Field(default="", description="Special requests")
    customer_email: str = Field(..., description="Customer email")
    customer_phone: str = Field(..., description="Customer phone")
    customer_name: str = Field(..., description="Customer name")

class BookingResponse(BaseModel):
    booking_id: str
    status: str
    message: str
    flow_run_id: Optional[str] = None

class BookingStatus(BaseModel):
    booking_id: str
    status: str
    created_at: str
    flow_run_id: Optional[str]
    customer_info: Dict[str, Any]
    travel_details: Dict[str, Any]
    progress: Dict[str, str]

class PaymentRequest(BaseModel):
    booking_id: str
    amount: float
    currency: str = "USD"
    payment_method: str = Field(..., description="card, paypal, bank_transfer, etc.")
    cardholder_name: Optional[str] = None
    card_number: Optional[str] = None
    expiry_month: Optional[int] = None
    expiry_year: Optional[int] = None
    cvv: Optional[str] = None
    billing_address: Optional[Dict[str, str]] = None

class PaymentResponse(BaseModel):
    payment_id: str
    status: str
    message: str
    transaction_id: Optional[str] = None
    amount: float
    currency: str

class CustomerProfile(BaseModel):
    email: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None
    date_of_birth: Optional[str] = None
    nationality: Optional[str] = None
    passport_number: Optional[str] = None
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    postal_code: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    dietary_restrictions: Optional[str] = None
    accessibility_needs: Optional[str] = None

class HotelBookingRequest(BaseModel):
    customer: Dict[str, Any]
    hotel_details: Dict[str, Any] = Field(..., description="Hotel search criteria including destination, dates, guests, budget, preferences")

class HotelSearchCriteria(BaseModel):
    destination: str
    check_in_date: str
    check_out_date: str
    guests: int
    rooms: int = 1
    budget_min: float
    budget_max: float
    room_type: Optional[str] = "standard"
    amenities: List[str] = []
    star_rating_min: Optional[int] = 3

class HotelOption(BaseModel):
    hotel_id: str
    name: str
    location: str
    star_rating: int
    price_per_night: float
    total_price: float
    amenities: List[str]
    room_type: str
    description: str
    cancellation_policy: str
    photos: List[str] = []

class HotelSelectionRequest(BaseModel):
    booking_id: str
    selected_hotel_id: str
    special_requests: Optional[str] = None
    guest_details: List[Dict[str, Any]] = []

class InsuranceRequest(BaseModel):
    booking_id: str
    insurance_type: str = Field(..., description="basic, comprehensive, premium")
    coverage_amount: float
    traveler_ages: List[int]

# In-memory storage for backward compatibility (will be replaced with DB queries)
bookings_db: Dict[str, Dict[str, Any]] = {}

def load_booking_from_db(booking_id: str) -> Optional[Dict[str, Any]]:
    """Load booking from database"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            columns = [desc[0] for desc in cursor.description]
            return dict(zip(columns, row))
        return None
    except Exception as e:
        print(f"Error loading booking: {e}")
        return None

def save_booking_to_db(booking_data: Dict[str, Any]):
    """Save booking to database"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT OR REPLACE INTO bookings (
                id, customer_name, customer_email, customer_phone, destination,
                check_in_date, check_out_date, guests, budget_max, hotel_preferences,
                transport_needed, special_requests, status, flow_run_id, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, (
            booking_data["booking_id"],
            booking_data["customer_info"]["name"],
            booking_data["customer_info"]["email"],
            booking_data["customer_info"]["phone"],
            booking_data["travel_details"]["destination"],
            booking_data["travel_details"]["check_in_date"],
            booking_data["travel_details"]["check_out_date"],
            booking_data["travel_details"]["guests"],
            booking_data["travel_details"]["budget_max"],
            json.dumps(booking_data["travel_details"].get("hotel_preferences", [])),
            booking_data["travel_details"]["transport_needed"],
            booking_data["travel_details"]["special_requests"],
            booking_data["status"],
            booking_data.get("flow_run_id")
        ))
        
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error saving booking: {e}")

def get_all_bookings() -> List[Dict[str, Any]]:
    """Get all bookings from database"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM bookings ORDER BY created_at DESC")
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        conn.close()
        
        bookings = []
        for row in rows:
            booking_dict = dict(zip(columns, row))
            # Convert to old format for compatibility
            booking = {
                "booking_id": booking_dict["id"],
                "status": booking_dict["status"],
                "created_at": booking_dict["created_at"],
                "flow_run_id": booking_dict["flow_run_id"],
                "customer_info": {
                    "name": booking_dict["customer_name"],
                    "email": booking_dict["customer_email"],
                    "phone": booking_dict["customer_phone"]
                },
                "travel_details": {
                    "destination": booking_dict["destination"],
                    "check_in_date": booking_dict["check_in_date"],
                    "check_out_date": booking_dict["check_out_date"],
                    "guests": booking_dict["guests"],
                    "budget_max": booking_dict["budget_max"],
                    "hotel_preferences": json.loads(booking_dict["hotel_preferences"] or "[]"),
                    "transport_needed": booking_dict["transport_needed"],
                    "special_requests": booking_dict["special_requests"]
                }
            }
            bookings.append(booking)
        
        return bookings
    except Exception as e:
        print(f"Error getting bookings: {e}")
        return []

def load_bookings():
    """Load bookings from database (replaces file-based loading)"""
    global bookings_db
    bookings = get_all_bookings()
    bookings_db = {booking["booking_id"]: booking for booking in bookings}

def save_bookings():
    """Save bookings (now handled by individual DB operations)"""
    pass

async def call_flow_engine(endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
    """Call the flow engine API"""
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.post(f"{FLOW_ENGINE_URL}/{endpoint}", json=data)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            raise HTTPException(status_code=500, detail=f"Flow engine error: {str(e)}")

async def get_flow_logs(run_id: str) -> Dict[str, Any]:
    """Get flow execution logs"""
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.get(f"{FLOW_ENGINE_URL}/runs/{run_id}/logs")
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            return {"logs": [], "error": str(e)}

def format_travel_request(request: TravelRequest) -> str:
    """Format travel request into natural language"""
    preferences_text = ", ".join(request.hotel_preferences) if request.hotel_preferences else "no specific preferences"
    transport_text = "We will need airport transfers and local transportation." if request.transport_needed else "We don't need transportation arrangements."
    
    return f"""Hi! I need to book a trip to {request.destination} for {request.guests} people. 
We are arriving on {request.check_in_date} and departing on {request.check_out_date}. 
Our budget is up to ${request.budget_max} per night for hotels. 
We prefer hotels with {preferences_text}. 
{transport_text}
{request.special_requests}
My name is {request.customer_name}, email is {request.customer_email} and phone is {request.customer_phone}."""

@app.on_event("startup")
async def startup_event():
    """Initialize database and load existing bookings on startup"""
    init_database()
    load_bookings()
    log_audit_event("SYSTEM", "APPLICATION_STARTED", details="Travel Partner Application started")
    print("🚀 Travel Partner Application started!")
    print("📱 Frontend available at: http://localhost:8080")
    print("🔗 API docs at: http://localhost:8080/docs")
    print(f"💾 Database: {DB_PATH}")
    print(f"📋 Audit log: {AUDIT_LOG_PATH}")

@app.get("/", response_class=HTMLResponse)
async def get_homepage():
    """Serve the Travel Partner homepage with flow visualization"""
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Travel Partner - AI Travel Booking</title>
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body { 
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
            }
            .navbar {
                background: rgba(255,255,255,0.95);
                backdrop-filter: blur(10px);
                padding: 1rem 2rem;
                display: flex;
                justify-content: space-between;
                align-items: center;
                box-shadow: 0 2px 20px rgba(0,0,0,0.1);
            }
            .logo-nav {
                display: flex;
                align-items: center;
                font-size: 1.5rem;
                font-weight: bold;
                color: #333;
            }
            .nav-links {
                display: flex;
                gap: 2rem;
            }
            .nav-link {
                color: #667eea;
                text-decoration: none;
                font-weight: 500;
                padding: 0.5rem 1rem;
                border-radius: 25px;
                transition: all 0.3s;
            }
            .nav-link:hover {
                background: #667eea;
                color: white;
            }
            .container { 
                background: white; 
                padding: 3rem; 
                border-radius: 20px; 
                box-shadow: 0 20px 60px rgba(0,0,0,0.1);
                max-width: 1000px;
                width: 90%;
                margin: 2rem auto;
                text-align: center;
            }
            .header { margin-bottom: 2rem; }
            .logo { font-size: 3rem; margin-bottom: 1rem; }
            h1 { color: #333; margin-bottom: 0.5rem; font-size: 2.5rem; }
            .subtitle { color: #666; font-size: 1.2rem; margin-bottom: 2rem; }
            .features { 
                display: grid; 
                grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
                gap: 1.5rem;
                margin: 2rem 0; 
                text-align: left;
            }
            .feature { 
                display: flex; 
                align-items: center; 
                padding: 1.5rem;
                background: #f8f9ff;
                border-radius: 15px;
                transition: transform 0.3s;
            }
            .feature:hover { transform: translateY(-5px); }
            .feature-icon { font-size: 2rem; margin-right: 1rem; }
            .flow-section {
                margin: 3rem 0;
                padding: 2rem;
                background: #f8f9ff;
                border-radius: 20px;
            }
            .flow-title {
                color: #333;
                font-size: 1.8rem;
                margin-bottom: 1.5rem;
            }
            .flow-diagram {
                display: flex;
                justify-content: center;
                align-items: center;
                gap: 1rem;
                flex-wrap: wrap;
                margin: 2rem 0;
            }
            .flow-node {
                background: white;
                padding: 1rem;
                border-radius: 15px;
                box-shadow: 0 4px 15px rgba(0,0,0,0.1);
                text-align: center;
                min-width: 120px;
                transition: all 0.3s;
            }
            .flow-node:hover {
                transform: scale(1.05);
                box-shadow: 0 8px 25px rgba(0,0,0,0.15);
            }
            .flow-emoji { font-size: 2rem; margin-bottom: 0.5rem; }
            .flow-label { font-size: 0.9rem; font-weight: bold; color: #333; }
            .flow-arrow { font-size: 1.5rem; color: #667eea; }
            .action-buttons {
                display: flex;
                gap: 1rem;
                justify-content: center;
                flex-wrap: wrap;
                margin-top: 2rem;
            }
            .cta-button, .secondary-button {
                padding: 1rem 2rem;
                border: none;
                border-radius: 50px;
                font-size: 1.1rem;
                font-weight: bold;
                cursor: pointer;
                transition: all 0.3s;
                text-decoration: none;
                display: inline-block;
            }
            .cta-button {
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
            }
            .cta-button:hover { transform: translateY(-2px); }
            .secondary-button {
                background: transparent;
                color: #667eea;
                border: 2px solid #667eea;
            }
            .secondary-button:hover {
                background: #667eea;
                color: white;
            }
            .stats-section {
                margin: 2rem 0;
                display: flex;
                justify-content: space-around;
                text-align: center;
            }
            .stat {
                padding: 1rem;
            }
            .stat-number {
                font-size: 2rem;
                font-weight: bold;
                color: #667eea;
            }
            .stat-label {
                color: #666;
                font-size: 0.9rem;
            }
        </style>
    </head>
    <body>
        <nav class="navbar">
            <div class="logo-nav">✈️🤖 Travel Partner</div>
            <div class="nav-links">
                <a href="/" class="nav-link">Home</a>
                <a href="/docs" class="nav-link">API</a>
                <a href="/bookings" class="nav-link">Bookings</a>
                <a href="/flow" class="nav-link">Flow Designer</a>
                <a href="http://localhost:5173" class="nav-link" target="_blank">Flow Canvas</a>
            </div>
        </nav>

        <div class="container">
            <div class="header">
                <div class="logo">✈️🤖</div>
                <h1>Travel Partner</h1>
                <p class="subtitle">AI-Powered Travel Booking Platform</p>
            </div>
            
            <div class="flow-section">
                <h2 class="flow-title">🔄 AI Agent Flow Pipeline</h2>
                <div class="flow-diagram">
                    <div class="flow-node">
                        <div class="flow-emoji">✈️</div>
                        <div class="flow-label">Customer<br>Request</div>
                    </div>
                    <div class="flow-arrow">→</div>
                    <div class="flow-node">
                        <div class="flow-emoji">📋</div>
                        <div class="flow-label">Request<br>Parser</div>
                    </div>
                    <div class="flow-arrow">→</div>
                    <div class="flow-node">
                        <div class="flow-emoji">🏨</div>
                        <div class="flow-label">Hotel<br>Searcher</div>
                    </div>
                    <div class="flow-arrow">→</div>
                    <div class="flow-node">
                        <div class="flow-emoji">🚗</div>
                        <div class="flow-label">Transport<br>Coordinator</div>
                    </div>
                    <div class="flow-arrow">→</div>
                    <div class="flow-node">
                        <div class="flow-emoji">📅</div>
                        <div class="flow-label">Itinerary<br>Generator</div>
                    </div>
                    <div class="flow-arrow">→</div>
                    <div class="flow-node">
                        <div class="flow-emoji">📧</div>
                        <div class="flow-label">Confirmation<br>Sender</div>
                    </div>
                </div>
            </div>
            
            <div class="features">
                <div class="feature">
                    <span class="feature-icon">🏨</span>
                    <div>
                        <strong>Smart Hotel Search</strong><br>
                        AI finds the perfect hotels matching your preferences and budget
                    </div>
                </div>
                <div class="feature">
                    <span class="feature-icon">🚕</span>
                    <div>
                        <strong>Transport Coordination</strong><br>
                        Automatic airport transfers and local transportation booking
                    </div>
                </div>
                <div class="feature">
                    <span class="feature-icon">📅</span>
                    <div>
                        <strong>Complete Itineraries</strong><br>
                        Detailed day-by-day travel schedules with recommendations
                    </div>
                </div>
                <div class="feature">
                    <span class="feature-icon">📧</span>
                    <div>
                        <strong>Instant Confirmations</strong><br>
                        Professional booking confirmations and 24/7 support
                    </div>
                </div>
            </div>

            <div class="stats-section">
                <div class="stat">
                    <div class="stat-number" id="bookingCount">0</div>
                    <div class="stat-label">Total Bookings</div>
                </div>
                <div class="stat">
                    <div class="stat-number">6</div>
                    <div class="stat-label">AI Agents</div>
                </div>
                <div class="stat">
                    <div class="stat-number">99%</div>
                    <div class="stat-label">Success Rate</div>
                </div>
            </div>
            
            <div class="action-buttons">
                <a href="/docs" class="cta-button">
                    🚀 Start Booking Now
                </a>
                <a href="/hotel-booking" class="cta-button" style="background: linear-gradient(45deg, #ff6b6b, #ee5a52); margin-left: 1rem;">
                    🏨 Book Hotel Only
                </a>
                <a href="http://localhost:5173" class="secondary-button" target="_blank">
                    🎨 View Flow Canvas
                </a>
                <a href="/bookings-page" class="secondary-button">
                    📋 View All Bookings
                </a>
                <a href="/payments-page" class="secondary-button">
                    💳 Payment Center
                </a>
                <a href="/customers-page" class="secondary-button">
                    👥 Customer Hub
                </a>
                <a href="/audit" class="secondary-button">
                    📊 Audit Logs
                </a>
                <a href="/flow" class="secondary-button">
                    ⚙️ Flow Designer
                </a>
            </div>
        </div>

        <script>
            // Load booking count
            fetch('/bookings')
                .then(response => response.json())
                .then(data => {
                    document.getElementById('bookingCount').textContent = data.total || 0;
                })
                .catch(err => console.log('Could not load booking count'));
        </script>
    </body>
    </html>
    """

@app.post("/book", response_model=BookingResponse)
async def create_booking(request: TravelRequest, background_tasks: BackgroundTasks):
    """Create a new travel booking using the Travel Partner Flow"""
    
    # Generate booking ID
    booking_id = f"TRV-{datetime.now().strftime('%Y%m%d')}-{str(uuid.uuid4())[:8].upper()}"
    
    # Log audit event
    log_audit_event("BOOKING", "BOOKING_CREATED", booking_id, 
                   f"New booking for {request.destination}", True)
    
    # Format travel request for the flow
    travel_request_text = format_travel_request(request)
    
    # Call the flow engine
    flow_data = {
        "context": {
            "input": travel_request_text,
            "booking_id": booking_id,
            "customer_name": request.customer_name
        }
    }
    
    try:
        # Start the travel partner flow
        flow_response = await call_flow_engine("runFlow", flow_data)
        flow_run_id = flow_response.get("runId")
        
        # Store booking information
        booking_data = {
            "booking_id": booking_id,
            "status": "processing",
            "created_at": datetime.now().isoformat(),
            "flow_run_id": flow_run_id,
            "customer_info": {
                "name": request.customer_name,
                "email": request.customer_email,
                "phone": request.customer_phone
            },
            "travel_details": request.dict(),
            "progress": {
                "customer_request": "completed",
                "request_parser": "pending",
                "hotel_searcher": "pending",
                "transport_coordinator": "pending",
                "itinerary_generator": "pending",
                "confirmation_sender": "pending"
            }
        }
        
        # Save to database and in-memory cache
        save_booking_to_db(booking_data)
        bookings_db[booking_id] = booking_data
        
        # Save customer preferences
        save_customer_preferences(request.customer_email, request.hotel_preferences)
        
        # Schedule background task to monitor flow progress
        background_tasks.add_task(monitor_booking_progress, booking_id, flow_run_id)
        
        log_audit_event("BOOKING", "FLOW_STARTED", booking_id, 
                       f"Flow execution started with ID {flow_run_id}", True)
        
        return BookingResponse(
            booking_id=booking_id,
            status="processing",
            message=f"Your travel booking has been initiated! Booking ID: {booking_id}",
            flow_run_id=flow_run_id
        )
        
    except Exception as e:
        log_audit_event("BOOKING", "BOOKING_FAILED", booking_id, 
                       f"Failed to create booking: {str(e)}", False)
        raise HTTPException(status_code=500, detail=f"Failed to create booking: {str(e)}")

@app.get("/bookings/{booking_id}", response_model=BookingStatus)
async def get_booking_status(booking_id: str):
    """Get booking status and progress"""
    
    if booking_id not in bookings_db:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    booking_data = bookings_db[booking_id]
    
    # Update progress if flow is still running
    if booking_data.get("flow_run_id") and booking_data["status"] == "processing":
        await update_booking_progress(booking_id)
    
    return BookingStatus(**booking_data)

@app.get("/bookings")
async def list_bookings():
    """List all bookings"""
    bookings = get_all_bookings()
    return {
        "bookings": bookings,
        "total": len(bookings)
    }

@app.get("/bookings/{booking_id}/details", response_class=HTMLResponse)
async def booking_details_page(booking_id: str):
    """Beautiful booking details page"""
    booking = load_booking_from_db(booking_id)
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    # Get agent logs
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT agent_name, agent_type, status, started_at, completed_at, duration_ms
            FROM agent_logs WHERE booking_id = ? ORDER BY started_at
        """, (booking_id,))
        agent_logs = cursor.fetchall()
        conn.close()
    except:
        agent_logs = []
    
    hotel_prefs = json.loads(booking["hotel_preferences"] or "[]")
    
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Booking Details - {booking_id}</title>
        <style>
            * {{ margin: 0; padding: 0; box-sizing: border-box; }}
            body {{ 
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
                padding: 2rem;
            }}
            .container {{
                max-width: 1000px;
                margin: 0 auto;
                background: white;
                border-radius: 20px;
                overflow: hidden;
                box-shadow: 0 20px 60px rgba(0,0,0,0.1);
            }}
            .header {{
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                padding: 2rem;
                text-align: center;
            }}
            .booking-id {{
                font-size: 2.5rem;
                font-weight: bold;
                margin-bottom: 0.5rem;
            }}
            .booking-status {{
                font-size: 1.2rem;
                opacity: 0.9;
            }}
            .content {{
                padding: 2rem;
            }}
            .details-grid {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
                gap: 2rem;
                margin-bottom: 2rem;
            }}
            .detail-card {{
                background: #f8f9ff;
                padding: 1.5rem;
                border-radius: 15px;
                border-left: 4px solid #667eea;
            }}
            .card-title {{
                font-size: 1.3rem;
                font-weight: bold;
                color: #333;
                margin-bottom: 1rem;
                display: flex;
                align-items: center;
                gap: 0.5rem;
            }}
            .card-content {{
                color: #666;
                line-height: 1.6;
            }}
            .info-row {{
                display: flex;
                justify-content: space-between;
                margin-bottom: 0.5rem;
                padding: 0.3rem 0;
            }}
            .info-label {{
                font-weight: 600;
                color: #333;
            }}
            .info-value {{
                color: #666;
            }}
            .status-badge {{
                display: inline-block;
                padding: 0.3rem 1rem;
                border-radius: 20px;
                font-size: 0.9rem;
                font-weight: bold;
                text-transform: uppercase;
            }}
            .status-processing {{ background: #fff3cd; color: #856404; }}
            .status-completed {{ background: #d4edda; color: #155724; }}
            .status-failed {{ background: #f8d7da; color: #721c24; }}
            .agent-timeline {{
                margin-top: 2rem;
            }}
            .timeline-item {{
                display: flex;
                align-items: center;
                margin-bottom: 1rem;
                padding: 1rem;
                background: #f8f9ff;
                border-radius: 10px;
            }}
            .timeline-icon {{
                font-size: 1.5rem;
                margin-right: 1rem;
                width: 40px;
                text-align: center;
            }}
            .timeline-content {{
                flex: 1;
            }}
            .timeline-name {{
                font-weight: bold;
                color: #333;
            }}
            .timeline-status {{
                font-size: 0.9rem;
                color: #666;
            }}
            .back-button {{
                display: inline-block;
                padding: 0.75rem 1.5rem;
                background: #667eea;
                color: white;
                text-decoration: none;
                border-radius: 25px;
                font-weight: bold;
                margin-bottom: 2rem;
                transition: all 0.3s;
            }}
            .back-button:hover {{
                transform: translateY(-2px);
                box-shadow: 0 5px 15px rgba(102, 126, 234, 0.3);
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <div class="booking-id">✈️ {booking_id}</div>
                <div class="booking-status">
                    <span class="status-badge status-{booking['status']}">{booking['status'].title()}</span>
                </div>
            </div>
            
            <div class="content">
                <a href="/bookings-page" class="back-button">← Back to All Bookings</a>
                
                <div class="details-grid">
                    <div class="detail-card">
                        <div class="card-title">👤 Customer Information</div>
                        <div class="card-content">
                            <div class="info-row">
                                <span class="info-label">Name:</span>
                                <span class="info-value">{booking['customer_name']}</span>
                            </div>
                            <div class="info-row">
                                <span class="info-label">Email:</span>
                                <span class="info-value">{booking['customer_email']}</span>
                            </div>
                            <div class="info-row">
                                <span class="info-label">Phone:</span>
                                <span class="info-value">{booking['customer_phone']}</span>
                            </div>
                        </div>
                    </div>
                    
                    <div class="detail-card">
                        <div class="card-title">🏖️ Travel Details</div>
                        <div class="card-content">
                            <div class="info-row">
                                <span class="info-label">Destination:</span>
                                <span class="info-value">{booking['destination']}</span>
                            </div>
                            <div class="info-row">
                                <span class="info-label">Check-in:</span>
                                <span class="info-value">{booking['check_in_date']}</span>
                            </div>
                            <div class="info-row">
                                <span class="info-label">Check-out:</span>
                                <span class="info-value">{booking['check_out_date']}</span>
                            </div>
                            <div class="info-row">
                                <span class="info-label">Guests:</span>
                                <span class="info-value">{booking['guests']}</span>
                            </div>
                            <div class="info-row">
                                <span class="info-label">Budget:</span>
                                <span class="info-value">${booking['budget_max']}/night</span>
                            </div>
                        </div>
                    </div>
                    
                    <div class="detail-card">
                        <div class="card-title">🏨 Preferences</div>
                        <div class="card-content">
                            <div class="info-row">
                                <span class="info-label">Hotel Preferences:</span>
                            </div>
                            {chr(10).join(f'<div style="margin-left: 1rem; color: #667eea;">• {pref}</div>' for pref in hotel_prefs)}
                            <div class="info-row" style="margin-top: 1rem;">
                                <span class="info-label">Transport:</span>
                                <span class="info-value">{'Yes' if booking['transport_needed'] else 'No'}</span>
                            </div>
                            {f'<div class="info-row"><span class="info-label">Special Requests:</span><span class="info-value">{booking["special_requests"]}</span></div>' if booking['special_requests'] else ''}
                        </div>
                    </div>
                    
                    <div class="detail-card">
                        <div class="card-title">📊 Booking Info</div>
                        <div class="card-content">
                            <div class="info-row">
                                <span class="info-label">Created:</span>
                                <span class="info-value">{booking['created_at']}</span>
                            </div>
                            <div class="info-row">
                                <span class="info-label">Flow Run ID:</span>
                                <span class="info-value" style="font-family: monospace; font-size: 0.8rem;">{booking['flow_run_id'] or 'N/A'}</span>
                            </div>
                            <div class="info-row">
                                <span class="info-label">Last Updated:</span>
                                <span class="info-value">{booking['updated_at']}</span>
                            </div>
                        </div>
                    </div>
                </div>
                
                <div class="agent-timeline">
                    <h3 style="color: #333; margin-bottom: 1rem;">🤖 AI Agent Processing Timeline</h3>
                    <div class="timeline-item">
                        <div class="timeline-icon">✈️</div>
                        <div class="timeline-content">
                            <div class="timeline-name">Customer Request</div>
                            <div class="timeline-status">Initial request processed</div>
                        </div>
                    </div>
                    <div class="timeline-item">
                        <div class="timeline-icon">📋</div>
                        <div class="timeline-content">
                            <div class="timeline-name">Request Parser</div>
                            <div class="timeline-status">Extracting structured information</div>
                        </div>
                    </div>
                    <div class="timeline-item">
                        <div class="timeline-icon">🏨</div>
                        <div class="timeline-content">
                            <div class="timeline-name">Hotel Searcher</div>
                            <div class="timeline-status">Finding available hotels</div>
                        </div>
                    </div>
                    <div class="timeline-item">
                        <div class="timeline-icon">🚗</div>
                        <div class="timeline-content">
                            <div class="timeline-name">Transport Coordinator</div>
                            <div class="timeline-status">Arranging transportation</div>
                        </div>
                    </div>
                    <div class="timeline-item">
                        <div class="timeline-icon">📅</div>
                        <div class="timeline-content">
                            <div class="timeline-name">Itinerary Generator</div>
                            <div class="timeline-status">Creating travel schedule</div>
                        </div>
                    </div>
                    <div class="timeline-item">
                        <div class="timeline-icon">📧</div>
                        <div class="timeline-content">
                            <div class="timeline-name">Confirmation Sender</div>
                            <div class="timeline-status">Sending final confirmation</div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </body>
    </html>
    """

@app.get("/bookings-page", response_class=HTMLResponse)
async def bookings_page():
    """Beautiful bookings list page"""
    bookings = get_all_bookings()
    
    bookings_html = ""
    for booking in bookings:
        status_class = f"status-{booking['status']}"
        bookings_html += f"""
        <div class="booking-card" onclick="window.location.href='/bookings/{booking['booking_id']}/details'">
            <div class="booking-header">
                <div class="booking-id">{booking['booking_id']}</div>
                <span class="status-badge {status_class}">{booking['status'].title()}</span>
            </div>
            <div class="booking-details">
                <div class="detail-item">
                    <span class="detail-icon">👤</span>
                    <span>{booking['customer_info']['name']}</span>
                </div>
                <div class="detail-item">
                    <span class="detail-icon">📍</span>
                    <span>{booking['travel_details']['destination']}</span>
                </div>
                <div class="detail-item">
                    <span class="detail-icon">📅</span>
                    <span>{booking['travel_details']['check_in_date']} → {booking['travel_details']['check_out_date']}</span>
                </div>
                <div class="detail-item">
                    <span class="detail-icon">👥</span>
                    <span>{booking['travel_details']['guests']} guests</span>
                </div>
                <div class="detail-item">
                    <span class="detail-icon">💰</span>
                    <span>${booking['travel_details']['budget_max']}/night</span>
                </div>
            </div>
            <div class="booking-footer">
                <span class="created-date">Created: {booking['created_at'][:19]}</span>
                <span class="view-details">View Details →</span>
            </div>
        </div>
        """
    
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>All Bookings - Travel Partner</title>
        <style>
            * {{ margin: 0; padding: 0; box-sizing: border-box; }}
            body {{ 
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                background: #f5f7fa;
                min-height: 100vh;
                padding: 2rem;
            }}
            .header {{
                text-align: center;
                margin-bottom: 3rem;
            }}
            .title {{
                font-size: 3rem;
                color: #333;
                margin-bottom: 0.5rem;
            }}
            .subtitle {{
                color: #666;
                font-size: 1.2rem;
            }}
            .stats-bar {{
                display: flex;
                justify-content: center;
                gap: 2rem;
                margin: 2rem 0;
                flex-wrap: wrap;
            }}
            .stat {{
                background: white;
                padding: 1rem 2rem;
                border-radius: 15px;
                text-align: center;
                box-shadow: 0 5px 15px rgba(0,0,0,0.05);
            }}
            .stat-number {{
                font-size: 2rem;
                font-weight: bold;
                color: #667eea;
            }}
            .stat-label {{
                color: #666;
                font-size: 0.9rem;
            }}
            .bookings-container {{
                max-width: 1200px;
                margin: 0 auto;
                display: grid;
                grid-template-columns: repeat(auto-fill, minmax(400px, 1fr));
                gap: 2rem;
            }}
            .booking-card {{
                background: white;
                border-radius: 15px;
                padding: 1.5rem;
                box-shadow: 0 5px 20px rgba(0,0,0,0.1);
                cursor: pointer;
                transition: all 0.3s;
                border: 2px solid transparent;
            }}
            .booking-card:hover {{
                transform: translateY(-5px);
                border-color: #667eea;
                box-shadow: 0 10px 30px rgba(0,0,0,0.15);
            }}
            .booking-header {{
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 1rem;
                padding-bottom: 0.5rem;
                border-bottom: 1px solid #f0f0f0;
            }}
            .booking-id {{
                font-size: 1.2rem;
                font-weight: bold;
                color: #333;
            }}
            .status-badge {{
                padding: 0.3rem 1rem;
                border-radius: 20px;
                font-size: 0.8rem;
                font-weight: bold;
                text-transform: uppercase;
            }}
            .status-processing {{ background: #fff3cd; color: #856404; }}
            .status-completed {{ background: #d4edda; color: #155724; }}
            .status-failed {{ background: #f8d7da; color: #721c24; }}
            .booking-details {{
                margin: 1rem 0;
            }}
            .detail-item {{
                display: flex;
                align-items: center;
                margin-bottom: 0.5rem;
                color: #666;
            }}
            .detail-icon {{
                margin-right: 0.5rem;
                font-size: 1rem;
            }}
            .booking-footer {{
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-top: 1rem;
                padding-top: 0.5rem;
                border-top: 1px solid #f0f0f0;
                font-size: 0.9rem;
            }}
            .created-date {{
                color: #999;
            }}
            .view-details {{
                color: #667eea;
                font-weight: bold;
            }}
            .back-button {{
                display: inline-block;
                padding: 0.75rem 1.5rem;
                background: #667eea;
                color: white;
                text-decoration: none;
                border-radius: 25px;
                font-weight: bold;
                margin: 0 2rem 2rem;
                transition: all 0.3s;
            }}
            .back-button:hover {{
                transform: translateY(-2px);
                box-shadow: 0 5px 15px rgba(102, 126, 234, 0.3);
            }}
            .no-bookings {{
                text-align: center;
                color: #666;
                font-size: 1.2rem;
                margin: 3rem 0;
            }}
        </style>
    </head>
    <body>
        <a href="/" class="back-button">← Back to Home</a>
        
        <div class="header">
            <h1 class="title">📋 All Bookings</h1>
            <p class="subtitle">Manage your travel bookings</p>
        </div>
        
        <div class="stats-bar">
            <div class="stat">
                <div class="stat-number">{len(bookings)}</div>
                <div class="stat-label">Total Bookings</div>
            </div>
            <div class="stat">
                <div class="stat-number">{len([b for b in bookings if b['status'] == 'processing'])}</div>
                <div class="stat-label">Processing</div>
            </div>
            <div class="stat">
                <div class="stat-number">{len([b for b in bookings if b['status'] == 'completed'])}</div>
                <div class="stat-label">Completed</div>
            </div>
        </div>
        
        <div class="bookings-container">
            {bookings_html if bookings else '<div class="no-bookings">No bookings found. <a href="/docs" style="color: #667eea;">Create your first booking</a></div>'}
        </div>
    </body>
    </html>
    """

@app.get("/flow", response_class=HTMLResponse)
async def flow_designer():
    """Flow Designer page with flow visualization and management"""
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Flow Designer - Travel Partner</title>
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body { 
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                background: #f5f7fa;
                min-height: 100vh;
            }
            .navbar {
                background: white;
                padding: 1rem 2rem;
                display: flex;
                justify-content: space-between;
                align-items: center;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            }
            .logo-nav {
                display: flex;
                align-items: center;
                font-size: 1.5rem;
                font-weight: bold;
                color: #333;
            }
            .nav-links {
                display: flex;
                gap: 2rem;
            }
            .nav-link {
                color: #667eea;
                text-decoration: none;
                font-weight: 500;
                padding: 0.5rem 1rem;
                border-radius: 25px;
                transition: all 0.3s;
            }
            .nav-link:hover {
                background: #667eea;
                color: white;
            }
            .main-content {
                padding: 2rem;
                max-width: 1200px;
                margin: 0 auto;
            }
            .page-header {
                text-align: center;
                margin-bottom: 3rem;
            }
            .page-title {
                font-size: 2.5rem;
                color: #333;
                margin-bottom: 0.5rem;
            }
            .page-subtitle {
                color: #666;
                font-size: 1.2rem;
            }
            .flow-controls {
                display: flex;
                justify-content: center;
                gap: 1rem;
                margin-bottom: 2rem;
                flex-wrap: wrap;
            }
            .control-button {
                padding: 0.75rem 1.5rem;
                border: none;
                border-radius: 25px;
                font-weight: bold;
                cursor: pointer;
                transition: all 0.3s;
                text-decoration: none;
                display: inline-block;
            }
            .primary-btn {
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
            }
            .secondary-btn {
                background: white;
                color: #667eea;
                border: 2px solid #667eea;
            }
            .success-btn {
                background: #28a745;
                color: white;
            }
            .control-button:hover {
                transform: translateY(-2px);
            }
            .flow-container {
                background: white;
                border-radius: 20px;
                padding: 2rem;
                box-shadow: 0 10px 30px rgba(0,0,0,0.1);
                margin-bottom: 2rem;
            }
            .flow-visual {
                display: flex;
                justify-content: center;
                align-items: center;
                gap: 1rem;
                flex-wrap: wrap;
                padding: 2rem;
                background: #f8f9ff;
                border-radius: 15px;
                margin: 1rem 0;
            }
            .agent-node {
                background: white;
                padding: 1.5rem;
                border-radius: 15px;
                box-shadow: 0 5px 20px rgba(0,0,0,0.1);
                text-align: center;
                min-width: 140px;
                transition: all 0.3s;
                cursor: pointer;
                border: 2px solid transparent;
            }
            .agent-node:hover {
                transform: scale(1.05);
                border-color: #667eea;
            }
            .agent-emoji { font-size: 2.5rem; margin-bottom: 0.5rem; }
            .agent-label { 
                font-size: 0.9rem; 
                font-weight: bold; 
                color: #333;
                margin-bottom: 0.3rem;
            }
            .agent-type {
                font-size: 0.7rem;
                color: #666;
                background: #f0f0f0;
                padding: 0.2rem 0.5rem;
                border-radius: 10px;
            }
            .flow-arrow { 
                font-size: 2rem; 
                color: #667eea;
                animation: pulse 2s infinite;
            }
            @keyframes pulse {
                0%, 100% { opacity: 0.7; }
                50% { opacity: 1; }
            }
            .flow-info {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
                gap: 2rem;
                margin-top: 2rem;
            }
            .info-card {
                background: white;
                padding: 1.5rem;
                border-radius: 15px;
                box-shadow: 0 5px 15px rgba(0,0,0,0.05);
                border-left: 4px solid #667eea;
            }
            .info-title {
                font-size: 1.2rem;
                font-weight: bold;
                color: #333;
                margin-bottom: 0.5rem;
            }
            .info-description {
                color: #666;
                line-height: 1.5;
            }
            .flow-status {
                background: #e8f5e8;
                border: 1px solid #4caf50;
                border-radius: 10px;
                padding: 1rem;
                margin: 1rem 0;
                text-align: center;
            }
            .status-online {
                color: #2e7d32;
                font-weight: bold;
            }
            .test-section {
                background: #fff3cd;
                border: 1px solid #ffc107;
                border-radius: 15px;
                padding: 2rem;
                margin-top: 2rem;
            }
            .test-title {
                font-size: 1.3rem;
                font-weight: bold;
                color: #856404;
                margin-bottom: 1rem;
                text-align: center;
            }
            .test-form {
                display: flex;
                flex-direction: column;
                gap: 1rem;
                max-width: 600px;
                margin: 0 auto;
            }
            .form-group {
                display: flex;
                flex-direction: column;
                gap: 0.5rem;
            }
            .form-label {
                font-weight: bold;
                color: #333;
            }
            .form-input, .form-textarea {
                padding: 0.75rem;
                border: 2px solid #ddd;
                border-radius: 10px;
                font-size: 1rem;
                transition: border-color 0.3s;
            }
            .form-input:focus, .form-textarea:focus {
                outline: none;
                border-color: #667eea;
            }
            .form-textarea {
                resize: vertical;
                min-height: 100px;
            }
        </style>
    </head>
    <body>
        <nav class="navbar">
            <div class="logo-nav">✈️🤖 Travel Partner - Flow Designer</div>
            <div class="nav-links">
                <a href="/" class="nav-link">Home</a>
                <a href="/docs" class="nav-link">API</a>
                <a href="/bookings" class="nav-link">Bookings</a>
                <a href="/flow" class="nav-link">Flow Designer</a>
                <a href="http://localhost:5173" class="nav-link" target="_blank">Flow Canvas</a>
            </div>
        </nav>

        <div class="main-content">
            <div class="page-header">
                <h1 class="page-title">🔧 Flow Designer</h1>
                <p class="page-subtitle">Manage and visualize your Travel Partner AI agent flow</p>
            </div>

            <div class="flow-controls">
                <button class="control-button primary-btn" onclick="loadFlowStatus()">
                    🔄 Refresh Flow
                </button>
                <a href="http://localhost:5173" class="control-button secondary-btn" target="_blank">
                    🎨 Open Canvas
                </a>
                <button class="control-button success-btn" onclick="testFlow()">
                    ⚡ Test Flow
                </button>
            </div>

            <div class="flow-status" id="flowStatus">
                <span class="status-online">✅ Flow Engine Online - Travel Partner Flow Active</span>
            </div>

            <div class="flow-container">
                <h2 style="text-align: center; color: #333; margin-bottom: 1rem;">Travel Partner Agent Pipeline</h2>
                
                <div class="flow-visual">
                    <div class="agent-node" onclick="showAgentInfo('trigger')">
                        <div class="agent-emoji">✈️</div>
                        <div class="agent-label">Customer Request</div>
                        <div class="agent-type">Trigger</div>
                    </div>
                    <div class="flow-arrow">→</div>
                    <div class="agent-node" onclick="showAgentInfo('parser')">
                        <div class="agent-emoji">📋</div>
                        <div class="agent-label">Request Parser</div>
                        <div class="agent-type">LLM Agent</div>
                    </div>
                    <div class="flow-arrow">→</div>
                    <div class="agent-node" onclick="showAgentInfo('hotel')">
                        <div class="agent-emoji">🏨</div>
                        <div class="agent-label">Hotel Searcher</div>
                        <div class="agent-type">LLM Agent</div>
                    </div>
                    <div class="flow-arrow">→</div>
                    <div class="agent-node" onclick="showAgentInfo('transport')">
                        <div class="agent-emoji">🚗</div>
                        <div class="agent-label">Transport Coordinator</div>
                        <div class="agent-type">LLM Agent</div>
                    </div>
                    <div class="flow-arrow">→</div>
                    <div class="agent-node" onclick="showAgentInfo('itinerary')">
                        <div class="agent-emoji">📅</div>
                        <div class="agent-label">Itinerary Generator</div>
                        <div class="agent-type">LLM Agent</div>
                    </div>
                    <div class="flow-arrow">→</div>
                    <div class="agent-node" onclick="showAgentInfo('confirmation')">
                        <div class="agent-emoji">📧</div>
                        <div class="agent-label">Confirmation Sender</div>
                        <div class="agent-type">LLM Agent</div>
                    </div>
                </div>
            </div>

            <div class="flow-info">
                <div class="info-card">
                    <div class="info-title">🎯 Flow Purpose</div>
                    <div class="info-description">
                        Automates complete travel booking process from customer request to final confirmation with personalized itineraries.
                    </div>
                </div>
                <div class="info-card">
                    <div class="info-title">⚡ AI Processing</div>
                    <div class="info-description">
                        Uses Ollama LLM (gemma3n:e4b) for intelligent parsing, recommendation, and content generation.
                    </div>
                </div>
                <div class="info-card">
                    <div class="info-title">🔄 Data Flow</div>
                    <div class="info-description">
                        Context-based data passing between agents ensures comprehensive and personalized travel solutions.
                    </div>
                </div>
                <div class="info-card">
                    <div class="info-title">📊 Integration</div>
                    <div class="info-description">
                        Seamlessly integrates with Travel Partner App for booking management and customer communication.
                    </div>
                </div>
            </div>

            <div class="test-section">
                <h3 class="test-title">🧪 Test Travel Partner Flow</h3>
                <div class="test-form">
                    <div class="form-group">
                        <label class="form-label">Travel Destination:</label>
                        <input type="text" class="form-input" id="destination" placeholder="e.g., Tokyo, Japan" value="Tokyo, Japan">
                    </div>
                    <div class="form-group">
                        <label class="form-label">Travel Details:</label>
                        <textarea class="form-textarea" id="travelDetails" placeholder="Describe your travel requirements...">Hi! I need to book a trip to Tokyo, Japan for 2 people. We are arriving on March 15th, 2025 and departing March 20th, 2025. Our budget is up to $300 per night for hotels. We prefer hotels with spa facilities and good restaurants nearby. We will need airport transfers and some local transportation. My email is john.doe@email.com and phone is +1-555-0123. This is for our anniversary celebration!</textarea>
                    </div>
                    <button class="control-button primary-btn" onclick="executeTestFlow()">
                        🚀 Execute Flow Test
                    </button>
                    <div id="testResult" style="margin-top: 1rem; padding: 1rem; background: #f8f9fa; border-radius: 10px; display: none;"></div>
                </div>
            </div>
        </div>

        <script>
            function showAgentInfo(agentType) {
                const agentInfo = {
                    trigger: "Receives and processes customer travel requests. Acts as the starting point for the entire booking pipeline.",
                    parser: "Analyzes travel requests using AI to extract structured information like destination, dates, preferences, and customer details.",
                    hotel: "Searches for suitable hotels based on customer preferences, budget, and destination using intelligent recommendation algorithms.",
                    transport: "Coordinates all transportation needs including airport transfers, local transport, and travel logistics.",
                    itinerary: "Creates comprehensive, personalized travel itineraries with detailed schedules and recommendations.",
                    confirmation: "Generates professional booking confirmations and manages customer communication throughout the process."
                };
                alert(agentInfo[agentType]);
            }

            function loadFlowStatus() {
                fetch('/health')
                    .then(response => response.json())
                    .then(data => {
                        const statusEl = document.getElementById('flowStatus');
                        if (data.flow_engine === 'healthy') {
                            statusEl.innerHTML = '<span class="status-online">✅ Flow Engine Online - Travel Partner Flow Active</span>';
                            statusEl.className = 'flow-status';
                            statusEl.style.background = '#e8f5e8';
                            statusEl.style.borderColor = '#4caf50';
                        } else {
                            statusEl.innerHTML = '<span style="color: #d32f2f;">❌ Flow Engine Offline</span>';
                            statusEl.style.background = '#ffebee';
                            statusEl.style.borderColor = '#f44336';
                        }
                    })
                    .catch(err => {
                        console.error('Failed to load flow status:', err);
                        document.getElementById('flowStatus').innerHTML = '<span style="color: #d32f2f;">❌ Unable to connect to Flow Engine</span>';
                    });
            }

            function testFlow() {
                window.scrollTo(0, document.body.scrollHeight);
                document.getElementById('travelDetails').focus();
            }

            async function executeTestFlow() {
                const destination = document.getElementById('destination').value;
                const travelDetails = document.getElementById('travelDetails').value;
                const resultEl = document.getElementById('testResult');
                
                if (!travelDetails.trim()) {
                    alert('Please enter travel details to test the flow.');
                    return;
                }

                resultEl.style.display = 'block';
                resultEl.innerHTML = '<div style="color: #667eea;">⏳ Executing Travel Partner Flow...</div>';

                try {
                    // Call flow engine directly
                    const response = await fetch('http://localhost:8000/runFlow', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json'
                        },
                        body: JSON.stringify({
                            context: {
                                input: travelDetails
                            }
                        })
                    });

                    if (!response.ok) {
                        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
                    }

                    const data = await response.json();
                    const runId = data.runId;

                    resultEl.innerHTML = `
                        <div style="color: #28a745; font-weight: bold;">✅ Flow Execution Started!</div>
                        <div>Run ID: ${runId}</div>
                        <div style="margin-top: 1rem;">
                            <a href="http://localhost:8000/runs/${runId}/logs" target="_blank" style="color: #667eea; text-decoration: none;">
                                📊 View Execution Logs
                            </a>
                        </div>
                        <div style="margin-top: 0.5rem; color: #666; font-size: 0.9rem;">
                            The flow is now processing your travel request through all 6 AI agents.
                        </div>
                    `;

                    // Monitor progress
                    setTimeout(() => {
                        monitorFlowExecution(runId);
                    }, 3000);

                } catch (error) {
                    console.error('Flow execution failed:', error);
                    resultEl.innerHTML = `
                        <div style="color: #d32f2f; font-weight: bold;">❌ Flow Execution Failed</div>
                        <div>Error: ${error.message}</div>
                        <div style="margin-top: 1rem; color: #666; font-size: 0.9rem;">
                            Make sure the Flow Engine is running on port 8000.
                        </div>
                    `;
                }
            }

            async function monitorFlowExecution(runId) {
                const resultEl = document.getElementById('testResult');
                try {
                    const response = await fetch(`http://localhost:8000/runs/${runId}/logs`);
                    const data = await response.json();
                    const logs = data.logs || [];
                    
                    const completedAgents = logs.filter(log => log.status === 'ok' && log.agentName).map(log => log.agentName);
                    
                    let progressHtml = `
                        <div style="color: #28a745; font-weight: bold;">✅ Flow Execution Started!</div>
                        <div>Run ID: ${runId}</div>
                        <div style="margin-top: 1rem;">
                            <strong>Agent Progress:</strong><br>
                    `;
                    
                    const agents = ['Customer Request', 'Request Parser', 'Hotel Searcher', 'Transport Coordinator', 'Itinerary Generator', 'Confirmation Sender'];
                    agents.forEach(agent => {
                        const completed = completedAgents.includes(agent);
                        progressHtml += `${completed ? '✅' : '⏳'} ${agent}<br>`;
                    });
                    
                    progressHtml += `
                        </div>
                        <div style="margin-top: 1rem;">
                            <a href="http://localhost:8000/runs/${runId}/logs" target="_blank" style="color: #667eea; text-decoration: none;">
                                📊 View Full Execution Logs
                            </a>
                        </div>
                    `;
                    
                    resultEl.innerHTML = progressHtml;
                    
                    // Continue monitoring if not all agents completed
                    if (completedAgents.length < 6) {
                        setTimeout(() => monitorFlowExecution(runId), 5000);
                    } else {
                        resultEl.innerHTML += '<div style="color: #28a745; margin-top: 1rem; font-weight: bold;">🎉 All agents completed successfully!</div>';
                    }
                    
                } catch (error) {
                    console.error('Failed to monitor flow execution:', error);
                }
            }

            // Load flow status on page load
            loadFlowStatus();
        </script>
    </body>
    </html>
    """

async def monitor_booking_progress(booking_id: str, flow_run_id: str):
    """Background task to monitor booking progress"""
    max_wait_time = 300  # 5 minutes
    check_interval = 5   # 5 seconds
    elapsed_time = 0
    
    while elapsed_time < max_wait_time:
        try:
            logs_response = await get_flow_logs(flow_run_id)
            logs = logs_response.get("logs", [])
            
            # Update progress based on completed agents
            completed_agents = []
            for log in logs:
                if log.get("status") == "ok" and log.get("agentName"):
                    completed_agents.append(log["agentName"])
            
            # Update booking progress
            if booking_id in bookings_db:
                progress = bookings_db[booking_id]["progress"]
                
                if "Request Parser" in completed_agents:
                    progress["request_parser"] = "completed"
                if "Hotel Searcher" in completed_agents:
                    progress["hotel_searcher"] = "completed"
                if "Transport Coordinator" in completed_agents:
                    progress["transport_coordinator"] = "completed"
                if "Itinerary Generator" in completed_agents:
                    progress["itinerary_generator"] = "completed"
                if "Confirmation Sender" in completed_agents:
                    progress["confirmation_sender"] = "completed"
                    bookings_db[booking_id]["status"] = "completed"
                
                save_bookings()
                
                # Check if all agents completed
                if all(status == "completed" for status in progress.values()):
                    break
            
            await asyncio.sleep(check_interval)
            elapsed_time += check_interval
            
        except Exception as e:
            print(f"Error monitoring booking {booking_id}: {e}")
            break
    
    # Mark as timeout if not completed
    if booking_id in bookings_db and bookings_db[booking_id]["status"] == "processing":
        bookings_db[booking_id]["status"] = "timeout"
        save_bookings()

async def update_booking_progress(booking_id: str):
    """Update booking progress from flow logs"""
    booking_data = bookings_db[booking_id]
    flow_run_id = booking_data.get("flow_run_id")
    
    if not flow_run_id:
        return
    
    try:
        logs_response = await get_flow_logs(flow_run_id)
        logs = logs_response.get("logs", [])
        
        # Check which agents have completed
        completed_agents = []
        for log in logs:
            if log.get("status") == "ok" and log.get("agentName"):
                completed_agents.append(log["agentName"])
        
        # Update progress
        progress = booking_data["progress"]
        
        if "Request Parser" in completed_agents:
            progress["request_parser"] = "completed"
        if "Hotel Searcher" in completed_agents:
            progress["hotel_searcher"] = "completed"
        if "Transport Coordinator" in completed_agents:
            progress["transport_coordinator"] = "completed"
        if "Itinerary Generator" in completed_agents:
            progress["itinerary_generator"] = "completed"
        if "Confirmation Sender" in completed_agents:
            progress["confirmation_sender"] = "completed"
            booking_data["status"] = "completed"
        
        save_bookings()
        
    except Exception as e:
        print(f"Error updating booking progress: {e}")

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Check if flow engine is accessible
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{FLOW_ENGINE_URL}/health")
            flow_engine_status = "healthy" if response.status_code == 200 else "unhealthy"
    except:
        flow_engine_status = "unreachable"
    
    return {
        "status": "healthy",
        "flow_engine": flow_engine_status,
        "total_bookings": len(bookings_db),
        "version": "1.0.0"
    }

# Payment Processing Endpoints
@app.post("/payments/process", response_model=PaymentResponse)
async def process_payment(payment_request: PaymentRequest):
    """Process a payment for a booking"""
    try:
        # Generate payment ID
        payment_id = f"pay_{str(uuid.uuid4())[:8].upper()}"
        
        # Connect to database
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Validate booking exists
        cursor.execute("SELECT * FROM bookings WHERE booking_id = ?", (payment_request.booking_id,))
        booking = cursor.fetchone()
        if not booking:
            conn.close()
            raise HTTPException(status_code=404, detail="Booking not found")
        
        # Simulate payment processing (in real app, integrate with Stripe/PayPal)
        payment_status = "completed" if payment_request.amount > 0 else "failed"
        transaction_id = f"txn_{str(uuid.uuid4())[:8].upper()}" if payment_status == "completed" else None
        
        # Store payment record
        cursor.execute("""
            INSERT INTO payments (
                payment_id, booking_id, amount, currency, payment_method,
                payment_status, transaction_date, payment_gateway, transaction_id,
                cardholder_name, last_four_digits, billing_address
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            payment_id, payment_request.booking_id, payment_request.amount,
            payment_request.currency, payment_request.payment_method,
            payment_status, datetime.now().isoformat(),
            "simulation_gateway", transaction_id,
            payment_request.cardholder_name,
            payment_request.card_number[-4:] if payment_request.card_number else None,
            json.dumps(payment_request.billing_address) if payment_request.billing_address else None
        ))
        
        # Update booking status if payment successful
        if payment_status == "completed":
            cursor.execute("UPDATE bookings SET status = 'paid' WHERE booking_id = ?", 
                         (payment_request.booking_id,))
        
        # Add payment audit log
        cursor.execute("""
            INSERT INTO payment_audit (
                audit_id, payment_id, action, old_status, new_status,
                amount, currency, payment_method, user_id, timestamp
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            f"audit_{str(uuid.uuid4())[:8].upper()}", payment_id, "payment_processed",
            "pending", payment_status, payment_request.amount,
            payment_request.currency, payment_request.payment_method,
            "system", datetime.now().isoformat()
        ))
        
        conn.commit()
        conn.close()
        
        # Log audit event
        await log_audit_event(
            "payment_processed",
            "payment",
            payment_id,
            {"booking_id": payment_request.booking_id, "amount": payment_request.amount},
            {"payment_id": payment_id, "status": payment_status}
        )
        
        return PaymentResponse(
            payment_id=payment_id,
            status=payment_status,
            message="Payment processed successfully" if payment_status == "completed" else "Payment failed",
            transaction_id=transaction_id,
            amount=payment_request.amount,
            currency=payment_request.currency
        )
        
    except Exception as e:
        print(f"Payment processing error: {e}")
        raise HTTPException(status_code=500, detail="Payment processing failed")

@app.get("/payments/booking/{booking_id}")
async def get_booking_payments(booking_id: str):
    """Get all payments for a booking"""
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM payments WHERE booking_id = ? ORDER BY transaction_date DESC
        """, (booking_id,))
        payments = cursor.fetchall()
        conn.close()
        
        return {
            "booking_id": booking_id,
            "payments": [dict(payment) for payment in payments],
            "total_paid": sum(payment["amount"] for payment in payments if payment["payment_status"] == "completed")
        }
    except Exception as e:
        print(f"Error fetching payments: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch payments")

# Customer Management Endpoints
@app.post("/customers/profile")
async def create_or_update_customer_profile(profile: CustomerProfile):
    """Create or update customer profile"""
    try:
        customer_id = f"cust_{str(uuid.uuid4())[:8].upper()}"
        
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Check if customer exists
        cursor.execute("SELECT customer_id FROM customers WHERE email = ?", (profile.email,))
        existing = cursor.fetchone()
        
        if existing:
            customer_id = existing["customer_id"]
            # Update existing customer
            cursor.execute("""
                UPDATE customers SET
                    first_name = ?, last_name = ?, phone = ?, date_of_birth = ?,
                    nationality = ?, passport_number = ?, address_line1 = ?,
                    address_line2 = ?, city = ?, state = ?, country = ?, postal_code = ?,
                    emergency_contact_name = ?, emergency_contact_phone = ?,
                    dietary_restrictions = ?, accessibility_needs = ?, updated_at = ?
                WHERE customer_id = ?
            """, (
                profile.first_name, profile.last_name, profile.phone, profile.date_of_birth,
                profile.nationality, profile.passport_number, profile.address_line1,
                profile.address_line2, profile.city, profile.state, profile.country,
                profile.postal_code, profile.emergency_contact_name,
                profile.emergency_contact_phone, profile.dietary_restrictions,
                profile.accessibility_needs, datetime.now().isoformat(), customer_id
            ))
        else:
            # Create new customer
            cursor.execute("""
                INSERT INTO customers (
                    customer_id, email, first_name, last_name, phone, date_of_birth,
                    nationality, passport_number, address_line1, address_line2,
                    city, state, country, postal_code, emergency_contact_name,
                    emergency_contact_phone, dietary_restrictions, accessibility_needs,
                    loyalty_tier, total_bookings, total_spent, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                customer_id, profile.email, profile.first_name, profile.last_name,
                profile.phone, profile.date_of_birth, profile.nationality,
                profile.passport_number, profile.address_line1, profile.address_line2,
                profile.city, profile.state, profile.country, profile.postal_code,
                profile.emergency_contact_name, profile.emergency_contact_phone,
                profile.dietary_restrictions, profile.accessibility_needs,
                "bronze", 0, 0.0, datetime.now().isoformat(), datetime.now().isoformat()
            ))
        
        conn.commit()
        conn.close()
        
        await log_audit_event(
            "customer_profile_updated",
            "customer",
            customer_id,
            {"email": profile.email},
            {"action": "profile_updated"}
        )
        
        return {"customer_id": customer_id, "message": "Profile updated successfully"}
        
    except Exception as e:
        print(f"Error updating customer profile: {e}")
        raise HTTPException(status_code=500, detail="Failed to update profile")

@app.get("/customers/{customer_id}/profile")
async def get_customer_profile(customer_id: str):
    """Get customer profile and booking history"""
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM customers WHERE customer_id = ?", (customer_id,))
        customer = cursor.fetchone()
        
        if not customer:
            conn.close()
            raise HTTPException(status_code=404, detail="Customer not found")
        
        # Get booking history
        cursor.execute("""
            SELECT booking_id, status, created_at, travel_details
            FROM bookings WHERE customer_info LIKE ? 
            ORDER BY created_at DESC LIMIT 10
        """, (f'%{customer["email"]}%',))
        bookings = cursor.fetchall()
        
        # Get payment history
        cursor.execute("""
            SELECT p.* FROM payments p
            JOIN bookings b ON p.booking_id = b.booking_id
            WHERE b.customer_info LIKE ?
            ORDER BY p.transaction_date DESC LIMIT 10
        """, (f'%{customer["email"]}%',))
        payments = cursor.fetchall()
        conn.close()
        
        return {
            "profile": dict(customer),
            "recent_bookings": [dict(booking) for booking in bookings],
            "recent_payments": [dict(payment) for payment in payments]
        }
        
    except Exception as e:
        print(f"Error fetching customer profile: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch profile")

# Travel Insurance Endpoints
@app.post("/insurance/quote")
async def get_insurance_quote(request: InsuranceRequest):
    """Get travel insurance quote"""
    try:
        # Simple quote calculation based on coverage type and traveler ages
        base_rates = {
            "basic": 50,
            "comprehensive": 100,
            "premium": 200
        }
        
        base_cost = base_rates.get(request.insurance_type, 50)
        age_multiplier = sum(1.2 if age > 65 else 1.1 if age > 50 else 1.0 for age in request.traveler_ages)
        coverage_multiplier = request.coverage_amount / 10000
        
        quote_amount = base_cost * age_multiplier * coverage_multiplier
        quote_id = f"quote_{str(uuid.uuid4())[:8].upper()}"
        
        return {
            "quote_id": quote_id,
            "booking_id": request.booking_id,
            "insurance_type": request.insurance_type,
            "coverage_amount": request.coverage_amount,
            "premium_amount": round(quote_amount, 2),
            "valid_until": (datetime.now() + timedelta(days=7)).isoformat(),
            "coverage_details": {
                "medical_coverage": request.coverage_amount * 0.6,
                "trip_cancellation": request.coverage_amount * 0.3,
                "baggage_coverage": request.coverage_amount * 0.1
            }
        }
        
    except Exception as e:
        print(f"Error generating insurance quote: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate quote")

@app.post("/insurance/purchase/{quote_id}")
async def purchase_insurance(quote_id: str, booking_id: str):
    """Purchase travel insurance with a quote"""
    try:
        policy_id = f"pol_{str(uuid.uuid4())[:8].upper()}"
        
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # In a real app, you'd validate the quote and process payment
        cursor.execute("""
            INSERT INTO travel_insurance (
                policy_id, booking_id, insurance_type, coverage_amount,
                premium_amount, policy_status, purchase_date,
                policy_start_date, policy_end_date
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            policy_id, booking_id, "comprehensive", 50000.0,
            150.0, "active", datetime.now().isoformat(),
            datetime.now().isoformat(),
            (datetime.now() + timedelta(days=365)).isoformat()
        ))
        
        conn.commit()
        conn.close()
        
        await log_audit_event(
            "insurance_purchased",
            "insurance",
            policy_id,
            {"quote_id": quote_id, "booking_id": booking_id},
            {"policy_id": policy_id, "status": "active"}
        )
        
        return {
            "policy_id": policy_id,
            "message": "Insurance purchased successfully",
            "policy_status": "active"
        }
        
    except Exception as e:
        print(f"Error purchasing insurance: {e}")
        raise HTTPException(status_code=500, detail="Failed to purchase insurance")

# Hotel Booking Endpoints
@app.post("/hotel/search")
async def search_hotels(criteria: HotelSearchCriteria):
    """Search for hotels based on customer criteria"""
    try:
        # Simulate hotel search with mock data
        mock_hotels = [
            {
                "hotel_id": f"hotel_{str(uuid.uuid4())[:8].upper()}",
                "name": "Grand Palace Hotel",
                "location": f"Downtown {criteria.destination}",
                "star_rating": 5,
                "price_per_night": criteria.budget_max * 0.8,
                "amenities": ["wifi", "pool", "gym", "spa", "restaurant", "room_service"],
                "room_type": criteria.room_type,
                "description": "Luxury hotel in prime location with world-class amenities",
                "cancellation_policy": "Free cancellation up to 24 hours before check-in",
                "photos": ["lobby.jpg", "room.jpg", "pool.jpg"]
            },
            {
                "hotel_id": f"hotel_{str(uuid.uuid4())[:8].upper()}",
                "name": "Business Center Inn",
                "location": f"Business District {criteria.destination}",
                "star_rating": 4,
                "price_per_night": criteria.budget_max * 0.6,
                "amenities": ["wifi", "gym", "business_center", "restaurant"],
                "room_type": criteria.room_type,
                "description": "Modern business hotel with excellent connectivity",
                "cancellation_policy": "Free cancellation up to 48 hours before check-in",
                "photos": ["exterior.jpg", "business_room.jpg", "lobby.jpg"]
            },
            {
                "hotel_id": f"hotel_{str(uuid.uuid4())[:8].upper()}",
                "name": "Budget Comfort Lodge",
                "location": f"Suburban {criteria.destination}",
                "star_rating": 3,
                "price_per_night": criteria.budget_min * 1.2,
                "amenities": ["wifi", "parking", "breakfast"],
                "room_type": criteria.room_type,
                "description": "Clean, comfortable accommodation with essential amenities",
                "cancellation_policy": "Free cancellation up to 72 hours before check-in",
                "photos": ["room.jpg", "breakfast.jpg"]
            }
        ]
        
        # Filter hotels by budget and requirements
        filtered_hotels = []
        for hotel in mock_hotels:
            if criteria.budget_min <= hotel["price_per_night"] <= criteria.budget_max:
                if hotel["star_rating"] >= criteria.star_rating_min:
                    # Calculate total price
                    check_in = datetime.fromisoformat(criteria.check_in_date)
                    check_out = datetime.fromisoformat(criteria.check_out_date)
                    nights = (check_out - check_in).days
                    hotel["total_price"] = hotel["price_per_night"] * nights * criteria.rooms
                    filtered_hotels.append(hotel)
        
        return {
            "search_criteria": criteria.dict(),
            "hotels_found": len(filtered_hotels),
            "hotels": filtered_hotels,
            "search_id": f"search_{str(uuid.uuid4())[:8].upper()}"
        }
        
    except Exception as e:
        print(f"Error searching hotels: {e}")
        raise HTTPException(status_code=500, detail="Hotel search failed")

@app.post("/hotel/book-request")
async def initiate_hotel_booking(request: HotelBookingRequest):
    """Initiate comprehensive hotel booking flow with agentic workflow"""
    try:
        booking_id = f"HTL-{datetime.now().strftime('%Y%m%d')}-{str(uuid.uuid4())[:8].upper()}"
        
        # Store booking request in database
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        booking_data = {
            "booking_id": booking_id,
            "booking_type": "hotel",
            "status": "searching",
            "customer_info": json.dumps(request.customer),
            "hotel_criteria": json.dumps(request.hotel_details),
            "created_at": datetime.now().isoformat(),
            "current_stage": "hotel_search"
        }
        
        cursor.execute("""
            INSERT INTO bookings (id, customer_name, customer_email, customer_phone, 
                                destination, check_in_date, check_out_date, guests, 
                                budget_max, hotel_preferences, special_requests, 
                                status, flow_run_id, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            booking_id, 
            request.customer["name"], 
            request.customer["email"], 
            request.customer["phone"],
            request.hotel_details.get("destination"),
            request.hotel_details.get("check_in_date"), 
            request.hotel_details.get("check_out_date"),
            request.hotel_details.get("guests", 1),
            request.hotel_details.get("budget_max", 0),
            json.dumps(request.hotel_details),
            request.hotel_details.get("special_requests", ""),
            "searching",
            None,
            datetime.now().isoformat()
        ))
        
        # Start the hotel booking flow
        flow_payload = {
            "booking_id": booking_id,
            "customer": request.customer,
            "hotel_requirements": request.hotel_details,
            "timestamp": datetime.now().isoformat()
        }
        
        # Trigger the hotel booking flow
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                # Use the correct flow engine endpoint
                flow_request = {
                    "context": {
                        "booking_id": booking_id,
                        "customer": request.customer,
                        "hotel_requirements": request.hotel_details,
                        "timestamp": datetime.now().isoformat(),
                        "input": f"Hotel booking request for {request.customer.get('name', 'Guest')} to {request.hotel_details.get('destination', 'unknown destination')}"
                    }
                }
                
                flow_response = await client.post(
                    f"{FLOW_ENGINE_URL}/runFlow",
                    json=flow_request
                )
                
                if flow_response.status_code == 200:
                    flow_result = flow_response.json()
                    cursor.execute("""
                        UPDATE bookings SET flow_run_id = ?, status = ? WHERE id = ?
                    """, (flow_result.get("runId"), "processing", booking_id))
                
            except Exception as flow_error:
                print(f"Flow execution error: {flow_error}")
                # Continue with local processing if flow engine is unavailable
        
        conn.commit()
        conn.close()
        
        await log_audit_event(
            "hotel_booking_initiated",
            "booking", 
            booking_id,
            {"customer": request.customer["name"], "destination": request.hotel_details.get("destination")},
            {"booking_id": booking_id, "status": "searching"}
        )
        
        return {
            "booking_id": booking_id,
            "status": "searching",
            "message": "Hotel booking request initiated. Our agents are searching for the best options for you.",
            "next_steps": [
                "Analyzing your requirements",
                "Searching available hotels", 
                "Comparing prices and amenities",
                "Preparing personalized recommendations"
            ]
        }
        
    except Exception as e:
        print(f"Error initiating hotel booking: {e}")
        raise HTTPException(status_code=500, detail="Failed to initiate hotel booking")

@app.post("/hotel/select")
async def select_hotel_option(selection: HotelSelectionRequest):
    """Handle customer hotel selection and proceed with booking"""
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Verify booking exists
        cursor.execute("SELECT * FROM bookings WHERE id = ?", (selection.booking_id,))
        booking = cursor.fetchone()
        
        if not booking:
            conn.close()
            raise HTTPException(status_code=404, detail="Booking not found")
        
        # Update booking with hotel selection
        cursor.execute("""
            UPDATE bookings SET 
                status = ?, 
                hotel_preferences = ?,
                updated_at = ?
            WHERE id = ?
        """, (
            "hotel_selected", 
            json.dumps({
                "selected_hotel_id": selection.selected_hotel_id,
                "special_requests": selection.special_requests,
                "guest_details": selection.guest_details,
                "selection_timestamp": datetime.now().isoformat()
            }),
            datetime.now().isoformat(),
            selection.booking_id
        ))
        
        # Generate booking confirmation details
        confirmation_number = f"CONF-{str(uuid.uuid4())[:12].upper()}"
        
        cursor.execute("""
            INSERT INTO agent_logs (
                booking_id, agent_name, agent_type, status,
                started_at, completed_at, duration_ms, output_data
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            selection.booking_id, "Hotel Selection Handler", "selection_handler",
            "completed", datetime.now().isoformat(), datetime.now().isoformat(), 150,
            f"Customer selected hotel {selection.selected_hotel_id}"
        ))
        
        conn.commit()
        conn.close()
        
        await log_audit_event(
            "hotel_selected",
            "booking",
            selection.booking_id, 
            {"hotel_id": selection.selected_hotel_id},
            {"confirmation_number": confirmation_number}
        )
        
        return {
            "booking_id": selection.booking_id,
            "confirmation_number": confirmation_number,
            "status": "hotel_selected",
            "message": "Hotel selected successfully! Proceeding with booking confirmation.",
            "next_steps": [
                "Confirming hotel availability",
                "Generating booking voucher", 
                "Processing payment",
                "Sending confirmation details"
            ]
        }
        
    except Exception as e:
        print(f"Error processing hotel selection: {e}")
        raise HTTPException(status_code=500, detail="Failed to process hotel selection")

@app.post("/hotel/confirm-booking/{booking_id}")
async def confirm_hotel_booking(booking_id: str):
    """Confirm hotel booking and generate final documents"""
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,))
        booking = cursor.fetchone()
        
        if not booking:
            conn.close()
            raise HTTPException(status_code=404, detail="Booking not found")
        
        # Generate final booking confirmation
        booking_reference = f"HTL-{str(uuid.uuid4())[:8].upper()}"
        
        confirmation_details = {
            "booking_reference": booking_reference,
            "status": "confirmed",
            "check_in_instructions": "Check-in starts at 3:00 PM. Please bring ID and confirmation.",
            "cancellation_policy": "Free cancellation up to 24 hours before check-in",
            "hotel_contact": "+1-555-HOTEL-1",
            "emergency_contact": "+1-555-EMERG-1",
            "amenities_access": "Pool: 6AM-10PM, Gym: 24/7, Spa: 9AM-8PM",
            "local_attractions": ["City Museum", "Central Park", "Shopping District"],
            "confirmed_at": datetime.now().isoformat()
        }
        
        cursor.execute("""
            UPDATE bookings SET 
                status = ?,
                confirmation_details = ?,
                updated_at = ?,
                completed_at = ?
            WHERE id = ?
        """, (
            "confirmed",
            json.dumps(confirmation_details),
            datetime.now().isoformat(),
            datetime.now().isoformat(),
            booking_id
        ))
        
        # Add confirmation agent log
        cursor.execute("""
            INSERT INTO agent_logs (
                booking_id, agent_name, agent_type, status,
                started_at, completed_at, duration_ms, output_data
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            booking_id, "Hotel Booking Agent", "hotel_booker",
            "completed", datetime.now().isoformat(), datetime.now().isoformat(), 200,
            f"Hotel booking confirmed with reference {booking_reference}"
        ))
        
        conn.commit()
        conn.close()
        
        await log_audit_event(
            "hotel_booking_confirmed",
            "booking",
            booking_id,
            {"booking_reference": booking_reference},
            {"status": "confirmed"}
        )
        
        return {
            "booking_id": booking_id,
            "booking_reference": booking_reference,
            "status": "confirmed", 
            "message": "Hotel booking confirmed successfully!",
            "confirmation_details": confirmation_details,
            "voucher_url": f"/hotel/voucher/{booking_id}",
            "payment_required": True,
            "payment_url": f"/hotel/payment/{booking_id}"
        }
        
    except Exception as e:
        print(f"Error confirming hotel booking: {e}")
        raise HTTPException(status_code=500, detail="Failed to confirm hotel booking")

@app.get("/hotel/voucher/{booking_id}", response_class=HTMLResponse)
async def get_hotel_voucher(booking_id: str):
    """Generate beautiful hotel booking voucher"""
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,))
        booking = cursor.fetchone()
        conn.close()
        
        if not booking:
            raise HTTPException(status_code=404, detail="Booking not found")
        
        confirmation_details = {}
        if booking["confirmation_details"]:
            try:
                confirmation_details = json.loads(booking["confirmation_details"])
            except:
                pass
        
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>🏨 Hotel Booking Voucher</title>
            <style>
                body {{ font-family: 'SF Pro Text', sans-serif; max-width: 800px; margin: 0 auto; padding: 2rem; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; }}
                .voucher {{ background: white; border-radius: 20px; padding: 3rem; box-shadow: 0 20px 40px rgba(0,0,0,0.1); }}
                .header {{ text-align: center; border-bottom: 3px solid #667eea; padding-bottom: 2rem; margin-bottom: 2rem; }}
                .title {{ font-size: 2.5rem; color: #667eea; margin-bottom: 0.5rem; }}
                .booking-ref {{ font-size: 1.2rem; color: #666; font-weight: 600; }}
                .section {{ margin-bottom: 2rem; }}
                .section h3 {{ color: #333; border-left: 4px solid #667eea; padding-left: 1rem; }}
                .detail-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; margin-top: 1rem; }}
                .detail-item {{ padding: 1rem; background: #f8f9ff; border-radius: 10px; }}
                .detail-label {{ font-weight: 600; color: #667eea; }}
                .qr-code {{ text-align: center; margin: 2rem 0; }}
                .footer {{ text-align: center; margin-top: 2rem; padding-top: 2rem; border-top: 1px solid #eee; color: #666; }}
            </style>
        </head>
        <body>
            <div class="voucher">
                <div class="header">
                    <h1 class="title">🏨 Hotel Booking Voucher</h1>
                    <div class="booking-ref">Booking Reference: {confirmation_details.get('booking_reference', booking_id)}</div>
                </div>
                
                <div class="section">
                    <h3>Guest Information</h3>
                    <div class="detail-grid">
                        <div class="detail-item">
                            <div class="detail-label">Primary Guest</div>
                            <div>{booking['customer_name'] if booking['customer_name'] else 'N/A'}</div>
                        </div>
                        <div class="detail-item">
                            <div class="detail-label">Contact</div>
                            <div>{booking['customer_email'] if booking['customer_email'] else 'N/A'}</div>
                        </div>
                    </div>
                </div>
                
                <div class="section">
                    <h3>Booking Details</h3>
                    <div class="detail-grid">
                        <div class="detail-item">
                            <div class="detail-label">Status</div>
                            <div style="color: #48bb78; font-weight: 600;">{booking['status'].title() if booking['status'] else 'Pending'}</div>
                        </div>
                        <div class="detail-item">
                            <div class="detail-label">Confirmation</div>
                            <div>{confirmation_details.get('confirmed_at', 'Pending')}</div>
                        </div>
                    </div>
                </div>
                
                <div class="section">
                    <h3>Important Information</h3>
                    <div class="detail-item">
                        <div class="detail-label">Check-in Instructions</div>
                        <div>{confirmation_details.get('check_in_instructions', 'Standard check-in procedures apply')}</div>
                    </div>
                </div>
                
                <div class="qr-code">
                    <div style="font-size: 4rem;">📱</div>
                    <div>Scan QR code at hotel reception</div>
                </div>
                
                <div class="footer">
                    <p>Thank you for choosing our hotel booking service!</p>
                    <p>For assistance, contact: support@travelpartner.com</p>
                </div>
            </div>
        </body>
        </html>
        """
        
    except Exception as e:
        print(f"Error generating voucher: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate voucher")

# Analytics and Reporting Endpoints
@app.get("/analytics/customer/{customer_id}")
async def get_customer_analytics(customer_id: str):
    """Get customer analytics and insights"""
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM customers WHERE customer_id = ?", (customer_id,))
        customer = cursor.fetchone()
        
        if not customer:
            conn.close()
            raise HTTPException(status_code=404, detail="Customer not found")
        
        # Get booking analytics
        cursor.execute("""
            SELECT COUNT(*) as total_bookings, 
                   SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed_bookings,
                   AVG(CASE WHEN status = 'completed' THEN 1.0 ELSE 0.0 END) as completion_rate
            FROM bookings WHERE customer_info LIKE ?
        """, (f'%{customer["email"]}%',))
        booking_stats = cursor.fetchone()
        
        # Get payment analytics
        cursor.execute("""
            SELECT SUM(p.amount) as total_spent, COUNT(*) as total_payments,
                   AVG(p.amount) as avg_transaction
            FROM payments p
            JOIN bookings b ON p.booking_id = b.booking_id
            WHERE b.customer_info LIKE ? AND p.payment_status = 'completed'
        """, (f'%{customer["email"]}%',))
        payment_stats = cursor.fetchone()
        conn.close()
        
        return {
            "customer_id": customer_id,
            "loyalty_tier": customer["loyalty_tier"],
            "booking_analytics": dict(booking_stats) if booking_stats else {},
            "payment_analytics": dict(payment_stats) if payment_stats else {},
            "customer_lifetime_value": payment_stats["total_spent"] if payment_stats and payment_stats["total_spent"] else 0
        }
        
    except Exception as e:
        print(f"Error fetching customer analytics: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch analytics")

@app.get("/payments-page", response_class=HTMLResponse)
async def payments_page():
    """Beautiful payments management page"""
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Get recent payments
        cursor.execute("""
            SELECT p.*, b.customer_info
            FROM payments p
            JOIN bookings b ON p.booking_id = b.booking_id
            ORDER BY p.transaction_date DESC
            LIMIT 20
        """)
        payments = cursor.fetchall()
        conn.close()
        
        payments_html = ""
        if payments:
            for payment in payments:
                customer_info = json.loads(payment["customer_info"]) if payment["customer_info"] else {}
                status_class = f"status-{payment['payment_status']}"
                
                payments_html += f"""
                <div class="payment-card">
                    <div class="payment-header">
                        <div class="payment-id">💳 {payment['payment_id']}</div>
                        <span class="status-badge {status_class}">{payment['payment_status'].title()}</span>
                    </div>
                    <div class="payment-details">
                        <div class="detail-item">
                            <span class="detail-icon">👤</span>
                            <span>{customer_info.get('name', 'Unknown Customer')}</span>
                        </div>
                        <div class="detail-item">
                            <span class="detail-icon">💰</span>
                            <span class="amount">{payment['currency']} {payment['amount']:.2f}</span>
                        </div>
                        <div class="detail-item">
                            <span class="detail-icon">💎</span>
                            <span>{payment['payment_method'].replace('_', ' ').title()}</span>
                        </div>
                        <div class="detail-item">
                            <span class="detail-icon">🗓️</span>
                            <span>{datetime.fromisoformat(payment['transaction_date']).strftime('%Y-%m-%d %H:%M')}</span>
                        </div>
                        {f'<div class="detail-item"><span class="detail-icon">🏦</span><span>{payment["transaction_id"]}</span></div>' if payment['transaction_id'] else ''}
                    </div>
                    <div class="booking-link">
                        <a href="/bookings/{payment['booking_id']}/details">View Booking →</a>
                    </div>
                </div>
                """
        else:
            payments_html = '<div class="no-payments">No payments found.</div>'
    
    except Exception as e:
        payments_html = f'<div class="error">Error loading payments: {e}</div>'
    
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>💳 Payment Management - Travel Partner</title>
        <style>
            * {{
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }}
            body {{
                font-family: 'SF Pro Text', -apple-system, BlinkMacSystemFont, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
                padding: 2rem;
            }}
            .back-button {{
                position: fixed;
                top: 2rem;
                left: 2rem;
                background: rgba(255, 255, 255, 0.2);
                color: white;
                padding: 0.75rem 1.5rem;
                border-radius: 50px;
                text-decoration: none;
                backdrop-filter: blur(10px);
                border: 1px solid rgba(255, 255, 255, 0.3);
                transition: all 0.3s ease;
                z-index: 1000;
            }}
            .back-button:hover {{
                background: rgba(255, 255, 255, 0.3);
                transform: translateY(-2px);
            }}
            .header {{
                text-align: center;
                margin: 6rem auto 4rem;
                max-width: 800px;
            }}
            .title {{
                font-size: 3.5rem;
                font-weight: 700;
                color: white;
                text-shadow: 0 4px 20px rgba(0,0,0,0.3);
                margin-bottom: 1rem;
            }}
            .subtitle {{
                font-size: 1.2rem;
                color: rgba(255, 255, 255, 0.9);
                opacity: 0.8;
            }}
            .payments-container {{
                max-width: 1200px;
                margin: 0 auto;
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
                gap: 2rem;
            }}
            .payment-card {{
                background: rgba(255, 255, 255, 0.95);
                border-radius: 20px;
                padding: 2rem;
                box-shadow: 0 8px 32px rgba(0,0,0,0.1);
                backdrop-filter: blur(10px);
                border: 1px solid rgba(255, 255, 255, 0.2);
                transition: all 0.3s ease;
                cursor: pointer;
            }}
            .payment-card:hover {{
                transform: translateY(-5px);
                box-shadow: 0 20px 40px rgba(0,0,0,0.2);
            }}
            .payment-header {{
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 1.5rem;
                padding-bottom: 1rem;
                border-bottom: 2px solid rgba(103, 126, 234, 0.1);
            }}
            .payment-id {{
                font-size: 1.1rem;
                font-weight: 600;
                color: #2d3748;
            }}
            .status-badge {{
                padding: 0.5rem 1rem;
                border-radius: 50px;
                font-size: 0.875rem;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 0.5px;
            }}
            .status-completed {{
                background: linear-gradient(45deg, #48bb78, #38a169);
                color: white;
            }}
            .status-pending {{
                background: linear-gradient(45deg, #ed8936, #dd6b20);
                color: white;
            }}
            .status-failed {{
                background: linear-gradient(45deg, #f56565, #e53e3e);
                color: white;
            }}
            .payment-details {{
                margin-bottom: 1.5rem;
            }}
            .detail-item {{
                display: flex;
                align-items: center;
                margin-bottom: 0.75rem;
                font-size: 1rem;
            }}
            .detail-icon {{
                margin-right: 0.75rem;
                font-size: 1.2rem;
                width: 24px;
            }}
            .amount {{
                font-weight: 700;
                font-size: 1.1rem;
                color: #2b6cb0;
            }}
            .booking-link {{
                text-align: center;
                margin-top: 1rem;
                padding-top: 1rem;
                border-top: 1px solid rgba(0,0,0,0.1);
            }}
            .booking-link a {{
                color: #667eea;
                text-decoration: none;
                font-weight: 600;
                transition: color 0.3s ease;
            }}
            .booking-link a:hover {{
                color: #5a67d8;
            }}
            .no-payments {{
                grid-column: 1 / -1;
                text-align: center;
                padding: 4rem;
                background: rgba(255, 255, 255, 0.95);
                border-radius: 20px;
                font-size: 1.2rem;
                color: #4a5568;
            }}
            .error {{
                grid-column: 1 / -1;
                text-align: center;
                padding: 2rem;
                background: rgba(248, 113, 113, 0.1);
                border-radius: 20px;
                color: #e53e3e;
                border: 2px solid rgba(248, 113, 113, 0.3);
            }}
        </style>
    </head>
    <body>
        <a href="/" class="back-button">← Back to Home</a>
        
        <div class="header">
            <h1 class="title">💳 Payment Management</h1>
            <p class="subtitle">Track and manage all payment transactions</p>
        </div>
        
        <div class="payments-container">
            {payments_html}
        </div>
    </body>
    </html>
    """

@app.get("/hotel-booking", response_class=HTMLResponse)
async def hotel_booking_page():
    """Beautiful hotel booking interface"""
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>🏨 Hotel Booking - Travel Partner</title>
        <style>
            * {{
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }}
            body {{
                font-family: 'SF Pro Text', -apple-system, BlinkMacSystemFont, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
                padding: 2rem;
            }}
            .back-button {{
                position: fixed;
                top: 2rem;
                left: 2rem;
                background: rgba(255, 255, 255, 0.2);
                color: white;
                padding: 0.75rem 1.5rem;
                border-radius: 50px;
                text-decoration: none;
                backdrop-filter: blur(10px);
                border: 1px solid rgba(255, 255, 255, 0.3);
                transition: all 0.3s ease;
                z-index: 1000;
            }}
            .back-button:hover {{
                background: rgba(255, 255, 255, 0.3);
                transform: translateY(-2px);
            }}
            .container {{
                max-width: 900px;
                margin: 4rem auto 2rem;
                background: rgba(255, 255, 255, 0.95);
                border-radius: 25px;
                box-shadow: 0 20px 40px rgba(0,0,0,0.1);
                backdrop-filter: blur(10px);
                overflow: hidden;
            }}
            .header {{
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                padding: 3rem 2rem;
                text-align: center;
            }}
            .title {{
                font-size: 2.5rem;
                font-weight: 700;
                margin-bottom: 0.5rem;
            }}
            .subtitle {{
                font-size: 1.2rem;
                opacity: 0.9;
            }}
            .form-container {{
                padding: 3rem 2rem;
            }}
            .form-section {{
                margin-bottom: 2.5rem;
            }}
            .section-title {{
                font-size: 1.3rem;
                font-weight: 600;
                color: #2d3748;
                margin-bottom: 1rem;
                display: flex;
                align-items: center;
                gap: 0.5rem;
            }}
            .form-grid {{
                display: grid;
                grid-template-columns: 1fr 1fr;
                gap: 1.5rem;
            }}
            .form-group {{
                margin-bottom: 1.5rem;
            }}
            .form-group.full-width {{
                grid-column: 1 / -1;
            }}
            label {{
                display: block;
                font-weight: 600;
                color: #4a5568;
                margin-bottom: 0.5rem;
            }}
            input, select, textarea {{
                width: 100%;
                padding: 1rem;
                border: 2px solid #e2e8f0;
                border-radius: 12px;
                font-size: 1rem;
                transition: all 0.3s ease;
            }}
            input:focus, select:focus, textarea:focus {{
                outline: none;
                border-color: #667eea;
                box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
            }}
            .amenities-grid {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
                gap: 1rem;
                margin-top: 1rem;
            }}
            .amenity-option {{
                display: flex;
                align-items: center;
                gap: 0.5rem;
                padding: 0.75rem;
                background: #f7fafc;
                border-radius: 8px;
                cursor: pointer;
                transition: all 0.3s ease;
            }}
            .amenity-option:hover {{
                background: #e2e8f0;
            }}
            .amenity-option input[type="checkbox"] {{
                width: auto;
                margin: 0;
            }}
            .submit-button {{
                width: 100%;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                border: none;
                padding: 1.2rem 2rem;
                border-radius: 15px;
                font-size: 1.1rem;
                font-weight: 600;
                cursor: pointer;
                transition: all 0.3s ease;
                text-transform: uppercase;
                letter-spacing: 1px;
            }}
            .submit-button:hover {{
                transform: translateY(-2px);
                box-shadow: 0 10px 25px rgba(102, 126, 234, 0.3);
            }}
            .budget-range {{
                display: flex;
                gap: 1rem;
                align-items: center;
            }}
            .budget-input {{
                flex: 1;
            }}
        </style>
    </head>
    <body>
        <a href="/" class="back-button">← Back to Home</a>
        
        <div class="container">
            <div class="header">
                <h1 class="title">🏨 Hotel Booking</h1>
                <p class="subtitle">Find and book the perfect hotel with our AI agents</p>
            </div>
            
            <div class="form-container">
                <form id="hotelBookingForm">
                    <div class="form-section">
                        <h3 class="section-title">👤 Guest Information</h3>
                        <div class="form-grid">
                            <div class="form-group">
                                <label for="guestName">Full Name</label>
                                <input type="text" id="guestName" name="guestName" required>
                            </div>
                            <div class="form-group">
                                <label for="guestEmail">Email Address</label>
                                <input type="email" id="guestEmail" name="guestEmail" required>
                            </div>
                            <div class="form-group">
                                <label for="guestPhone">Phone Number</label>
                                <input type="tel" id="guestPhone" name="guestPhone" required>
                            </div>
                            <div class="form-group">
                                <label for="guests">Number of Guests</label>
                                <select id="guests" name="guests" required>
                                    <option value="1">1 Guest</option>
                                    <option value="2">2 Guests</option>
                                    <option value="3">3 Guests</option>
                                    <option value="4">4 Guests</option>
                                    <option value="5">5+ Guests</option>
                                </select>
                            </div>
                        </div>
                    </div>
                    
                    <div class="form-section">
                        <h3 class="section-title">🗓️ Stay Details</h3>
                        <div class="form-grid">
                            <div class="form-group">
                                <label for="destination">Destination City</label>
                                <input type="text" id="destination" name="destination" placeholder="e.g., New York, Paris, Tokyo" required>
                            </div>
                            <div class="form-group">
                                <label for="rooms">Number of Rooms</label>
                                <select id="rooms" name="rooms" required>
                                    <option value="1">1 Room</option>
                                    <option value="2">2 Rooms</option>
                                    <option value="3">3 Rooms</option>
                                    <option value="4">4+ Rooms</option>
                                </select>
                            </div>
                            <div class="form-group">
                                <label for="checkIn">Check-in Date</label>
                                <input type="date" id="checkIn" name="checkIn" required>
                            </div>
                            <div class="form-group">
                                <label for="checkOut">Check-out Date</label>
                                <input type="date" id="checkOut" name="checkOut" required>
                            </div>
                        </div>
                    </div>
                    
                    <div class="form-section">
                        <h3 class="section-title">💰 Budget & Preferences</h3>
                        <div class="form-group">
                            <label>Budget Range (per night)</label>
                            <div class="budget-range">
                                <div class="budget-input">
                                    <input type="number" id="budgetMin" name="budgetMin" placeholder="Min $" min="50" required>
                                </div>
                                <span>to</span>
                                <div class="budget-input">
                                    <input type="number" id="budgetMax" name="budgetMax" placeholder="Max $" min="50" required>
                                </div>
                            </div>
                        </div>
                        <div class="form-grid">
                            <div class="form-group">
                                <label for="roomType">Preferred Room Type</label>
                                <select id="roomType" name="roomType">
                                    <option value="standard">Standard Room</option>
                                    <option value="deluxe">Deluxe Room</option>
                                    <option value="suite">Suite</option>
                                    <option value="executive">Executive Room</option>
                                </select>
                            </div>
                            <div class="form-group">
                                <label for="starRating">Minimum Star Rating</label>
                                <select id="starRating" name="starRating">
                                    <option value="3">3 Stars ⭐⭐⭐</option>
                                    <option value="4">4 Stars ⭐⭐⭐⭐</option>
                                    <option value="5">5 Stars ⭐⭐⭐⭐⭐</option>
                                </select>
                            </div>
                        </div>
                    </div>
                    
                    <div class="form-section">
                        <h3 class="section-title">🏊 Desired Amenities</h3>
                        <div class="amenities-grid">
                            <label class="amenity-option">
                                <input type="checkbox" name="amenities" value="wifi">
                                <span>📶 Free WiFi</span>
                            </label>
                            <label class="amenity-option">
                                <input type="checkbox" name="amenities" value="pool">
                                <span>🏊 Swimming Pool</span>
                            </label>
                            <label class="amenity-option">
                                <input type="checkbox" name="amenities" value="gym">
                                <span>💪 Fitness Center</span>
                            </label>
                            <label class="amenity-option">
                                <input type="checkbox" name="amenities" value="spa">
                                <span>🧖 Spa Services</span>
                            </label>
                            <label class="amenity-option">
                                <input type="checkbox" name="amenities" value="restaurant">
                                <span>🍽️ Restaurant</span>
                            </label>
                            <label class="amenity-option">
                                <input type="checkbox" name="amenities" value="parking">
                                <span>🚗 Free Parking</span>
                            </label>
                            <label class="amenity-option">
                                <input type="checkbox" name="amenities" value="breakfast">
                                <span>🥐 Breakfast</span>
                            </label>
                            <label class="amenity-option">
                                <input type="checkbox" name="amenities" value="business_center">
                                <span>💼 Business Center</span>
                            </label>
                        </div>
                    </div>
                    
                    <div class="form-section">
                        <div class="form-group full-width">
                            <label for="specialRequests">Special Requests (Optional)</label>
                            <textarea id="specialRequests" name="specialRequests" rows="3" 
                                placeholder="Any special requirements, dietary needs, accessibility requests, etc."></textarea>
                        </div>
                    </div>
                    
                    <button type="submit" class="submit-button">🔍 Find My Perfect Hotel</button>
                </form>
            </div>
        </div>
        
        <script>
            document.getElementById('hotelBookingForm').addEventListener('submit', async function(e) {{
                e.preventDefault();
                
                const formData = new FormData(this);
                const amenities = [];
                formData.getAll('amenities').forEach(amenity => amenities.push(amenity));
                
                const bookingData = {{
                    customer: {{
                        name: formData.get('guestName'),
                        email: formData.get('guestEmail'),
                        phone: formData.get('guestPhone')
                    }},
                    hotel_details: {{
                        destination: formData.get('destination'),
                        check_in_date: formData.get('checkIn'),
                        check_out_date: formData.get('checkOut'),
                        guests: parseInt(formData.get('guests')),
                        rooms: parseInt(formData.get('rooms')),
                        budget_min: parseFloat(formData.get('budgetMin')),
                        budget_max: parseFloat(formData.get('budgetMax')),
                        room_type: formData.get('roomType'),
                        star_rating_min: parseInt(formData.get('starRating')),
                        amenities: amenities,
                        special_requests: formData.get('specialRequests')
                    }}
                }};
                
                try {{
                    const submitButton = document.querySelector('.submit-button');
                    submitButton.textContent = '🔍 Searching Hotels...';
                    submitButton.disabled = true;
                    
                    const response = await fetch('/hotel/book-request', {{
                        method: 'POST',
                        headers: {{
                            'Content-Type': 'application/json'
                        }},
                        body: JSON.stringify(bookingData)
                    }});
                    
                    const result = await response.json();
                    
                    if (response.ok) {{
                        alert('Hotel search initiated! Booking ID: ' + result.booking_id);
                        window.location.href = '/bookings/' + result.booking_id + '/details';
                    }} else {{
                        throw new Error(result.detail || 'Booking failed');
                    }}
                }} catch (error) {{
                    alert('Error: ' + error.message);
                    const submitButton = document.querySelector('.submit-button');
                    submitButton.textContent = '🔍 Find My Perfect Hotel';
                    submitButton.disabled = false;
                }}
            }});
            
            // Set minimum date to today
            const today = new Date().toISOString().split('T')[0];
            document.getElementById('checkIn').min = today;
            document.getElementById('checkOut').min = today;
            
            // Update check-out minimum when check-in changes
            document.getElementById('checkIn').addEventListener('change', function() {{
                const checkInDate = new Date(this.value);
                checkInDate.setDate(checkInDate.getDate() + 1);
                document.getElementById('checkOut').min = checkInDate.toISOString().split('T')[0];
            }});
        </script>
    </body>
    </html>
    """

@app.get("/customers-page", response_class=HTMLResponse)
async def customers_page():
    """Beautiful customer management page"""
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Get customers with their booking counts
        cursor.execute("""
            SELECT c.*, 
                   0 as total_bookings,
                   0.0 as total_spent
            FROM customers c
            ORDER BY c.created_at DESC
            LIMIT 20
        """)
        customers = cursor.fetchall()
        conn.close()
        
        customers_html = ""
        if customers:
            for customer in customers:
                loyalty_class = f"tier-{customer['loyalty_tier']}"
                
                customers_html += f"""
                <div class="customer-card">
                    <div class="customer-header">
                        <div class="customer-name">
                            <span class="name">{customer['first_name'] or ''} {customer['last_name'] or ''}</span>
                            <span class="loyalty-badge {loyalty_class}">{customer['loyalty_tier'].title()}</span>
                        </div>
                        <div class="customer-stats">
                            <span class="stat">📊 {customer['total_bookings'] or 0} bookings</span>
                        </div>
                    </div>
                    <div class="customer-details">
                        <div class="detail-item">
                            <span class="detail-icon">📧</span>
                            <span>{customer['email']}</span>
                        </div>
                        {f'<div class="detail-item"><span class="detail-icon">📱</span><span>{customer["phone"]}</span></div>' if customer['phone'] else ''}
                        {f'<div class="detail-item"><span class="detail-icon">🌍</span><span>{customer["nationality"]}</span></div>' if customer['nationality'] else ''}
                        <div class="detail-item">
                            <span class="detail-icon">💰</span>
                            <span class="spent">Total Spent: ${customer['total_spent'] or 0:.2f}</span>
                        </div>
                        <div class="detail-item">
                            <span class="detail-icon">📅</span>
                            <span>Joined: {datetime.fromisoformat(customer['created_at']).strftime('%Y-%m-%d') if customer['created_at'] else 'Unknown'}</span>
                        </div>
                    </div>
                </div>
                """
        else:
            customers_html = '<div class="no-customers">No customers found.</div>'
    
    except Exception as e:
        customers_html = f'<div class="error">Error loading customers: {e}</div>'
    
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>👥 Customer Management - Travel Partner</title>
        <style>
            * {{
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }}
            body {{
                font-family: 'SF Pro Text', -apple-system, BlinkMacSystemFont, sans-serif;
                background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
                min-height: 100vh;
                padding: 2rem;
            }}
            .back-button {{
                position: fixed;
                top: 2rem;
                left: 2rem;
                background: rgba(255, 255, 255, 0.2);
                color: white;
                padding: 0.75rem 1.5rem;
                border-radius: 50px;
                text-decoration: none;
                backdrop-filter: blur(10px);
                border: 1px solid rgba(255, 255, 255, 0.3);
                transition: all 0.3s ease;
                z-index: 1000;
            }}
            .back-button:hover {{
                background: rgba(255, 255, 255, 0.3);
                transform: translateY(-2px);
            }}
            .header {{
                text-align: center;
                margin: 6rem auto 4rem;
                max-width: 800px;
            }}
            .title {{
                font-size: 3.5rem;
                font-weight: 700;
                color: white;
                text-shadow: 0 4px 20px rgba(0,0,0,0.3);
                margin-bottom: 1rem;
            }}
            .subtitle {{
                font-size: 1.2rem;
                color: rgba(255, 255, 255, 0.9);
                opacity: 0.8;
            }}
            .customers-container {{
                max-width: 1200px;
                margin: 0 auto;
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
                gap: 2rem;
            }}
            .customer-card {{
                background: rgba(255, 255, 255, 0.95);
                border-radius: 20px;
                padding: 2rem;
                box-shadow: 0 8px 32px rgba(0,0,0,0.1);
                backdrop-filter: blur(10px);
                border: 1px solid rgba(255, 255, 255, 0.2);
                transition: all 0.3s ease;
            }}
            .customer-card:hover {{
                transform: translateY(-5px);
                box-shadow: 0 20px 40px rgba(0,0,0,0.2);
            }}
            .customer-header {{
                margin-bottom: 1.5rem;
                padding-bottom: 1rem;
                border-bottom: 2px solid rgba(240, 147, 251, 0.1);
            }}
            .customer-name {{
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 0.5rem;
            }}
            .name {{
                font-size: 1.3rem;
                font-weight: 700;
                color: #2d3748;
            }}
            .loyalty-badge {{
                padding: 0.3rem 0.8rem;
                border-radius: 15px;
                font-size: 0.75rem;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 0.5px;
            }}
            .tier-bronze {{
                background: linear-gradient(45deg, #cd7f32, #b8860b);
                color: white;
            }}
            .tier-silver {{
                background: linear-gradient(45deg, #c0c0c0, #a8a8a8);
                color: white;
            }}
            .tier-gold {{
                background: linear-gradient(45deg, #ffd700, #ffb347);
                color: #2d3748;
            }}
            .tier-platinum {{
                background: linear-gradient(45deg, #e5e4e2, #bcc6cc);
                color: #2d3748;
            }}
            .customer-stats {{
                font-size: 0.9rem;
                color: #718096;
            }}
            .detail-item {{
                display: flex;
                align-items: center;
                margin-bottom: 0.75rem;
                font-size: 1rem;
            }}
            .detail-icon {{
                margin-right: 0.75rem;
                font-size: 1.2rem;
                width: 24px;
            }}
            .spent {{
                font-weight: 600;
                color: #38a169;
            }}
            .no-customers, .error {{
                grid-column: 1 / -1;
                text-align: center;
                padding: 4rem;
                background: rgba(255, 255, 255, 0.95);
                border-radius: 20px;
                font-size: 1.2rem;
                color: #4a5568;
            }}
            .error {{
                background: rgba(248, 113, 113, 0.1);
                color: #e53e3e;
                border: 2px solid rgba(248, 113, 113, 0.3);
            }}
        </style>
    </head>
    <body>
        <a href="/" class="back-button">← Back to Home</a>
        
        <div class="header">
            <h1 class="title">👥 Customer Management</h1>
            <p class="subtitle">View and manage customer profiles and loyalty tiers</p>
        </div>
        
        <div class="customers-container">
            {customers_html}
        </div>
    </body>
    </html>
    """

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)

# Additional routes for audit and customer management

@app.get("/audit", response_class=HTMLResponse)
async def audit_logs_page():
    """Beautiful audit logs page"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT timestamp, event_type, booking_id, action, details, success
            FROM audit_logs 
            ORDER BY timestamp DESC 
            LIMIT 100
        """)
        logs = cursor.fetchall()
        conn.close()
    except:
        logs = []
    
    logs_html = ""
    for log in logs:
        timestamp, event_type, booking_id, action, details, success = log
        success_class = "success" if success else "error"
        success_icon = "✅" if success else "❌"
        
        logs_html += f"""
        <div class="log-entry {success_class}">
            <div class="log-header">
                <div class="log-timestamp">{timestamp}</div>
                <div class="log-success">{success_icon}</div>
            </div>
            <div class="log-content">
                <div class="log-event">
                    <span class="event-type">{event_type}</span>
                    <span class="event-action">{action}</span>
                </div>
                {f'<div class="log-booking">Booking: {booking_id}</div>' if booking_id else ''}
                {f'<div class="log-details">{details}</div>' if details else ''}
            </div>
        </div>
        """
    
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Audit Logs - Travel Partner</title>
        <style>
            * {{ margin: 0; padding: 0; box-sizing: border-box; }}
            body {{ 
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                background: #f5f7fa;
                min-height: 100vh;
                padding: 2rem;
            }}
            .header {{
                text-align: center;
                margin-bottom: 3rem;
            }}
            .title {{
                font-size: 3rem;
                color: #333;
                margin-bottom: 0.5rem;
            }}
            .subtitle {{
                color: #666;
                font-size: 1.2rem;
            }}
            .logs-container {{
                max-width: 1000px;
                margin: 0 auto;
            }}
            .log-entry {{
                background: white;
                border-radius: 10px;
                padding: 1.5rem;
                margin-bottom: 1rem;
                box-shadow: 0 2px 10px rgba(0,0,0,0.05);
                border-left: 4px solid #667eea;
            }}
            .log-entry.error {{
                border-left-color: #dc3545;
            }}
            .log-header {{
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 0.5rem;
            }}
            .log-timestamp {{
                font-family: monospace;
                color: #666;
                font-size: 0.9rem;
            }}
            .log-success {{
                font-size: 1.2rem;
            }}
            .log-content {{
                color: #333;
            }}
            .log-event {{
                margin-bottom: 0.5rem;
            }}
            .event-type {{
                background: #667eea;
                color: white;
                padding: 0.2rem 0.8rem;
                border-radius: 15px;
                font-size: 0.8rem;
                font-weight: bold;
                margin-right: 0.5rem;
            }}
            .event-action {{
                font-weight: bold;
                color: #333;
            }}
            .log-booking {{
                color: #667eea;
                font-size: 0.9rem;
                margin: 0.3rem 0;
            }}
            .log-details {{
                color: #666;
                font-size: 0.9rem;
                margin-top: 0.5rem;
                padding: 0.5rem;
                background: #f8f9ff;
                border-radius: 5px;
            }}
            .back-button {{
                display: inline-block;
                padding: 0.75rem 1.5rem;
                background: #667eea;
                color: white;
                text-decoration: none;
                border-radius: 25px;
                font-weight: bold;
                margin-bottom: 2rem;
                transition: all 0.3s;
            }}
            .back-button:hover {{
                transform: translateY(-2px);
                box-shadow: 0 5px 15px rgba(102, 126, 234, 0.3);
            }}
            .refresh-button {{
                display: inline-block;
                padding: 0.75rem 1.5rem;
                background: #28a745;
                color: white;
                text-decoration: none;
                border-radius: 25px;
                font-weight: bold;
                margin-left: 1rem;
                transition: all 0.3s;
            }}
            .refresh-button:hover {{
                background: #218838;
            }}
            .no-logs {{
                text-align: center;
                color: #666;
                font-size: 1.2rem;
                margin: 3rem 0;
            }}
        </style>
    </head>
    <body>
        <a href="/" class="back-button">← Back to Home</a>
        <a href="/audit" class="refresh-button" onclick="location.reload()">🔄 Refresh Logs</a>
        
        <div class="header">
            <h1 class="title">📋 Audit Logs</h1>
            <p class="subtitle">System activity and booking events (Last 100 entries)</p>
        </div>
        
        <div class="logs-container">
            {logs_html if logs else '<div class="no-logs">No audit logs found.</div>'}
        </div>
    </body>
    </html>
    """
