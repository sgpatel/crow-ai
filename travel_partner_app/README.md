# Travel Partner Application

A specialized AI-powered travel booking application that utilizes the Travel Partner Agent Flow to provide comprehensive travel booking services.

## Features

🏨 **Smart Hotel Search** - AI finds the perfect hotels matching customer preferences  
🚕 **Transport Coordination** - Automatic airport transfers and local transportation  
📅 **Complete Itineraries** - Detailed day-by-day travel schedules  
📧 **Instant Confirmations** - Professional booking confirmations and support  

## Architecture

The Travel Partner App acts as a specialized frontend for the Travel Partner Agent Flow:

```
Travel Partner App (Port 8080)
          ↓
    Flow Engine API (Port 8000)
          ↓
    Travel Partner Agent Flow
          ↓
    6 AI Agents Processing Pipeline
```

## AI Agent Pipeline

1. **✈️ Customer Request** - Receives travel requests
2. **📋 Request Parser** - Extracts structured information
3. **🏨 Hotel Searcher** - Finds available hotels
4. **🚗 Transport Coordinator** - Arranges transportation
5. **📅 Itinerary Generator** - Creates detailed schedules
6. **📧 Confirmation Sender** - Sends booking confirmations

## Installation

1. **Install dependencies:**
```bash
pip install -r requirements.txt
```

2. **Start the Flow Engine** (if not already running):
```bash
cd ../backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

3. **Start the Travel Partner App:**
```bash
python main.py
```

The application will be available at:
- **Frontend:** http://localhost:8080
- **API Docs:** http://localhost:8080/docs
- **Health Check:** http://localhost:8080/health

## API Endpoints

### POST /book
Create a new travel booking

**Request Body:**
```json
{
  "destination": "Tokyo, Japan",
  "check_in_date": "2025-03-15",
  "check_out_date": "2025-03-20",
  "guests": 2,
  "budget_max": 300.0,
  "hotel_preferences": ["spa facilities", "good restaurants"],
  "transport_needed": true,
  "special_requests": "Anniversary celebration",
  "customer_email": "john@example.com",
  "customer_phone": "+1-555-0123",
  "customer_name": "John Doe"
}
```

**Response:**
```json
{
  "booking_id": "TRV-20250809-A1B2C3D4",
  "status": "processing",
  "message": "Your travel booking has been initiated!",
  "flow_run_id": "uuid-of-flow-execution"
}
```

### GET /bookings/{booking_id}
Get booking status and progress

**Response:**
```json
{
  "booking_id": "TRV-20250809-A1B2C3D4",
  "status": "processing",
  "created_at": "2025-08-09T17:30:00",
  "flow_run_id": "uuid-of-flow-execution",
  "customer_info": {
    "name": "John Doe",
    "email": "john@example.com",
    "phone": "+1-555-0123"
  },
  "travel_details": {...},
  "progress": {
    "customer_request": "completed",
    "request_parser": "completed",
    "hotel_searcher": "processing",
    "transport_coordinator": "pending",
    "itinerary_generator": "pending",
    "confirmation_sender": "pending"
  }
}
```

### GET /bookings
List all bookings

### GET /health
Health check endpoint

## Usage Examples

### 1. Create a Booking via API

```bash
curl -X POST "http://localhost:8080/book" \
  -H "Content-Type: application/json" \
  -d '{
    "destination": "Paris, France",
    "check_in_date": "2025-04-10",
    "check_out_date": "2025-04-15",
    "guests": 2,
    "budget_max": 250.0,
    "hotel_preferences": ["central location", "breakfast included"],
    "transport_needed": true,
    "special_requests": "Honeymoon trip",
    "customer_email": "couple@example.com",
    "customer_phone": "+1-555-9876",
    "customer_name": "Jane & Mike Smith"
  }'
```

### 2. Check Booking Status

```bash
curl "http://localhost:8080/bookings/TRV-20250809-A1B2C3D4"
```

### 3. List All Bookings

```bash
curl "http://localhost:8080/bookings"
```

## Data Flow

1. **Customer submits** travel request via API
2. **Travel Partner App** formats request and calls Flow Engine
3. **Flow Engine** executes the 6-agent pipeline
4. **Background monitor** tracks progress and updates booking status
5. **Customer receives** real-time updates on booking progress
6. **Final confirmation** includes complete itinerary and booking details

## Integration with Flow Engine

The Travel Partner App integrates with the backend Flow Engine by:

- **Calling `/runFlow` endpoint** to execute the Travel Partner Agent Flow
- **Monitoring flow progress** via `/runs/{run_id}/logs` endpoint
- **Formatting travel requests** into natural language for LLM processing
- **Tracking booking status** through agent completion stages

## Development

### Project Structure
```
travel_partner_app/
├── main.py              # Main FastAPI application
├── requirements.txt     # Python dependencies
├── README.md           # This file
└── bookings.json       # Local booking storage (created automatically)
```

### Key Components

- **TravelRequest Model** - Pydantic model for travel booking requests
- **Booking Management** - In-memory storage with file persistence
- **Flow Engine Integration** - HTTP client for calling the agent flow
- **Progress Monitoring** - Background tasks for real-time updates
- **Web Interface** - Beautiful HTML frontend for easy access

## Production Considerations

For production deployment:

1. **Replace file storage** with a proper database (PostgreSQL/MongoDB)
2. **Add authentication** and user management
3. **Implement rate limiting** and request validation
4. **Add proper logging** and monitoring
5. **Use environment variables** for configuration
6. **Deploy with Docker** and proper load balancing

## Contributing

The Travel Partner App is designed to be:
- **Modular** - Easy to extend with new features
- **Scalable** - Can handle multiple concurrent bookings
- **Maintainable** - Clear separation of concerns
- **Observable** - Full logging and monitoring capabilities
