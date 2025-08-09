#!/usr/bin/env python3
"""
Travel Partner App Demo Script
Demonstrates the Travel Partner Application functionality
"""

import requests
import json
import time
from datetime import datetime, timedelta

# Configuration
TRAVEL_APP_URL = "http://localhost:8080"

def test_travel_booking():
    """Test creating a travel booking"""
    
    # Sample travel request
    travel_request = {
        "destination": "Tokyo, Japan",
        "check_in_date": "2025-03-15",
        "check_out_date": "2025-03-20", 
        "guests": 2,
        "budget_max": 300.0,
        "hotel_preferences": ["spa facilities", "good restaurants", "central location"],
        "transport_needed": True,
        "special_requests": "This is for our anniversary celebration! We love Japanese culture and would appreciate recommendations for traditional experiences.",
        "customer_email": "anniversary@example.com",
        "customer_phone": "+1-555-TRAVEL",
        "customer_name": "John & Sarah Doe"
    }
    
    print("🎯 Creating Travel Booking Request...")
    print(f"📍 Destination: {travel_request['destination']}")
    print(f"📅 Dates: {travel_request['check_in_date']} to {travel_request['check_out_date']}")
    print(f"👥 Guests: {travel_request['guests']}")
    print(f"💰 Budget: ${travel_request['budget_max']}/night")
    print(f"🏨 Preferences: {', '.join(travel_request['hotel_preferences'])}")
    print(f"📧 Contact: {travel_request['customer_email']}")
    print()
    
    try:
        # Create booking
        response = requests.post(f"{TRAVEL_APP_URL}/book", json=travel_request)
        response.raise_for_status()
        
        booking_data = response.json()
        booking_id = booking_data["booking_id"]
        
        print(f"✅ Booking Created Successfully!")
        print(f"🆔 Booking ID: {booking_id}")
        print(f"📊 Status: {booking_data['status']}")
        print(f"🔄 Flow Run ID: {booking_data.get('flow_run_id')}")
        print(f"💬 Message: {booking_data['message']}")
        print()
        
        # Monitor booking progress
        print("👀 Monitoring booking progress...")
        print("=" * 60)
        
        max_wait = 120  # 2 minutes
        check_interval = 10  # 10 seconds
        
        for i in range(max_wait // check_interval):
            time.sleep(check_interval)
            
            # Get booking status
            status_response = requests.get(f"{TRAVEL_APP_URL}/bookings/{booking_id}")
            status_response.raise_for_status()
            
            status_data = status_response.json()
            progress = status_data["progress"]
            
            print(f"⏰ Check #{i+1} - Status: {status_data['status'].upper()}")
            print("🔄 Agent Progress:")
            
            agents = [
                ("customer_request", "✈️  Customer Request"),
                ("request_parser", "📋 Request Parser"), 
                ("hotel_searcher", "🏨 Hotel Searcher"),
                ("transport_coordinator", "🚗 Transport Coordinator"),
                ("itinerary_generator", "📅 Itinerary Generator"),
                ("confirmation_sender", "📧 Confirmation Sender")
            ]
            
            for key, name in agents:
                status = progress.get(key, "pending")
                if status == "completed":
                    print(f"   ✅ {name}")
                elif status == "processing":
                    print(f"   🔄 {name} (processing...)")
                else:
                    print(f"   ⏳ {name} (pending)")
            
            print()
            
            if status_data["status"] == "completed":
                print("🎉 Booking completed successfully!")
                break
            elif status_data["status"] in ["failed", "timeout"]:
                print(f"❌ Booking {status_data['status']}")
                break
        
        return booking_id
        
    except requests.exceptions.RequestException as e:
        print(f"❌ API Error: {e}")
        return None
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

def check_app_status():
    """Check if the Travel Partner App is running"""
    try:
        response = requests.get(f"{TRAVEL_APP_URL}/health", timeout=5)
        response.raise_for_status()
        
        health_data = response.json()
        print("🏥 Health Check Results:")
        print(f"   App Status: {health_data['status']}")
        print(f"   Flow Engine: {health_data['flow_engine']}")
        print(f"   Total Bookings: {health_data['total_bookings']}")
        print(f"   Version: {health_data['version']}")
        print()
        
        return health_data['status'] == 'healthy'
        
    except requests.exceptions.RequestException as e:
        print(f"❌ Travel Partner App is not accessible: {e}")
        print(f"💡 Make sure it's running on {TRAVEL_APP_URL}")
        return False

def list_all_bookings():
    """List all existing bookings"""
    try:
        response = requests.get(f"{TRAVEL_APP_URL}/bookings")
        response.raise_for_status()
        
        data = response.json()
        bookings = data["bookings"]
        total = data["total"]
        
        print(f"📋 All Bookings ({total} total):")
        print("=" * 80)
        
        if not bookings:
            print("   No bookings found.")
            return
        
        for booking in bookings:
            print(f"🆔 ID: {booking['booking_id']}")
            print(f"👤 Customer: {booking['customer_info']['name']}")
            print(f"📍 Destination: {booking['travel_details']['destination']}")
            print(f"📅 Dates: {booking['travel_details']['check_in_date']} to {booking['travel_details']['check_out_date']}")
            print(f"📊 Status: {booking['status'].upper()}")
            print(f"🕐 Created: {booking['created_at']}")
            print("-" * 40)
        
    except requests.exceptions.RequestException as e:
        print(f"❌ Failed to list bookings: {e}")

def main():
    """Main demo function"""
    print("✈️🤖 Travel Partner Application Demo")
    print("=" * 50)
    print()
    
    # Check app status
    if not check_app_status():
        print("💡 To start the Travel Partner App:")
        print("   cd travel_partner_app && python launcher.py")
        return
    
    # List existing bookings
    list_all_bookings()
    print()
    
    # Ask user if they want to create a new booking
    create_new = input("🤔 Create a new demo booking? (y/N): ").lower().strip()
    
    if create_new in ['y', 'yes']:
        print()
        booking_id = test_travel_booking()
        
        if booking_id:
            print()
            print("🔗 Useful Links:")
            print(f"   Frontend: {TRAVEL_APP_URL}")
            print(f"   API Docs: {TRAVEL_APP_URL}/docs")
            print(f"   This Booking: {TRAVEL_APP_URL}/bookings/{booking_id}")
            print(f"   All Bookings: {TRAVEL_APP_URL}/bookings")
    
    else:
        print("👋 Demo completed. Visit the frontend at:", TRAVEL_APP_URL)

if __name__ == "__main__":
    main()
