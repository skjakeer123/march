#!/usr/bin/env python3
"""
Test script to verify Razorpay API keys are working correctly.
"""
import os
import razorpay
from dotenv import load_dotenv

# Load environment variables fromenv file
load_dotenv()

# Get keys from environment variables
RAZORPAY_KEY_ID = os.environ.get("RAZORPAY_KEY_ID")
RAZORPAY_KEY_SECRET = os.environ.get("RAZORPAY_KEY_SECRET")

def test_razorpay_connection():
    """Test if Razorpay client can be initialized and create a test order."""
    print("=" * 60)
    print("Testing Razorpay API Keys")
    print("=" * 60)

    if not RAZORPAY_KEY_ID or not RAZORPAY_KEY_SECRET:
        print("\n❌ ERROR: Razorpay credentials not found in environment variables.")
        print("Please ensure RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET are set in .env file.")
        return False

    print(f"\nKey ID: {RAZORPAY_KEY_ID}")
    print(f"Key Secret: {RAZORPAY_KEY_SECRET[:10]}... (hidden)")
    
    try:
        # Initialize client
        print("\n1. Initializing Razorpay client...")
        client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))
        print("   ✓ Client initialized successfully")
        
        # Try to create a test order
        print("\n2. Creating test order (₹1.00)...")
        order_data = {
            "amount": 100,  # Amount in paise (1 rupee)
            "currency": "INR",
            "receipt": "test_receipt_001",
            "payment_capture": 1
        }
        
        order = client.order.create(data=order_data)
        print("   ✓ Order created successfully!")
        print(f"\n   Order Details:")
        print(f"   - Order ID: {order['id']}")
        print(f"   - Amount: ₹{order['amount']/100:.2f}")
        print(f"   - Currency: {order['currency']}")
        print(f"   - Status: {order['status']}")
        print(f"   - Receipt: {order['receipt']}")
        
        print("\n" + "=" * 60)
        print("✅ SUCCESS: Razorpay API keys are working correctly!")
        print("=" * 60)
        print("\nYou can now use these keys in your application.")
        print("This order is in TEST MODE and will not process real payments.")
        
        return True
        
    except razorpay.errors.BadRequestError as e:
        print(f"\n   ✗ Bad Request Error: {e}")
        print("\n" + "=" * 60)
        print("❌ FAILED: Check your API keys or request parameters")
        print("=" * 60)
        return False
        
    except razorpay.errors.UnauthorizedError as e:
        print(f"\n   ✗ Unauthorized Error: {e}")
        print("\n" + "=" * 60)
        print("❌ FAILED: Invalid API keys")
        print("=" * 60)
        print("\nPlease verify:")
        print("1. Key ID is correct")
        print("2. Key Secret is correct")
        print("3. Keys are for the correct Razorpay account")
        return False
        
    except Exception as e:
        print(f"\n   ✗ Unexpected Error: {type(e).__name__}: {e}")
        print("\n" + "=" * 60)
        print("❌ FAILED: An unexpected error occurred")
        print("=" * 60)
        return False

if __name__ == "__main__":
    test_razorpay_connection()
