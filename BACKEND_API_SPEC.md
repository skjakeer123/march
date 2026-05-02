# Backend API Specification for Authentication & Payment Features

This document outlines the backend API endpoints that need to be implemented to support the new authentication, user management, and payment features.

## Database Schema

### User Collection/Table

```javascript
{
  _id: ObjectId or UUID,
  phone: String (unique, required, indexed),
  createdAt: DateTime,
  updatedAt: DateTime,
  questionCount: Number (default: 0),
  subscription: {
    active: Boolean (default: false),
    plan: String ('basic' | 'premium' | null),
    expiresAt: DateTime,
    paymentHistory: [
      {
        orderId: String,
        paymentId: String,
        amount: Number,
        plan: String,
        status: String ('success' | 'failed'),
        createdAt: DateTime
      }
    ]
  },
  chatHistory: [
    {
      message: String,
      timestamp: DateTime,
      type: String ('question' | 'answer'),
      category: String ('general' | 'policy' | 'comparison')
    }
  ]
}
```

## API Endpoints

### 1. Authentication (MSG91 OTP Integration)

**Note:** OTP sending and verification is handled by MSG91 widget on the frontend. Backend only needs to verify the MSG91 access token.

#### Verify MSG91 Access Token
```
POST /api/auth/verify-msg91-token
Content-Type: application/json

Request Body:
{
  "accessToken": "jwt_token_from_msg91_widget",
  "phone": "9876543210"
}

Response (200):
{
  "success": true,
  "user": {
    "phone": "9876543210",
    "questionCount": 0,
    "subscription": {
      "active": false,
      "plan": null
    },
    "chatHistory": [],
    "createdAt": "2024-01-01T00:00:00Z"
  }
}

Response (400):
{
  "success": false,
  "error": "Invalid access token"
}
```

**Implementation Notes:**
- Use MSG91's token verification API
- Create user if doesn't exist (first time login)
- Return or update user data
- No need to implement custom OTP logic

**MSG91 Token Verification Code:**
```javascript
const verifyMSG91Token = async (accessToken) => {
  const url = 'https://control.msg91.com/api/v5/widget/verifyAccessToken';
  
  const response = await fetch(url, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Accept': 'application/json',
    },
    body: JSON.stringify({
      authkey: '479172ACqG96156921bfa2P1',
      'access-token': accessToken
    })
  });

  const result = await response.json();
  
  if (result.type === 'success') {
    return {
      valid: true,
      data: result.data // Contains phone number and verification details
    };
  } else {
    return {
      valid: false,
      error: result.message
    };
  }
};
```

### 2. User Management

#### Get User Profile
```
GET /api/users/:phone
Authorization: Bearer TOKEN (optional)

Response (200):
{
  "success": true,
  "user": {
    "phone": "9876543210",
    "questionCount": 5,
    "subscription": {
      "active": true,
      "plan": "premium",
      "expiresAt": "2024-03-01T00:00:00Z"
    },
    "chatHistory": [...]
  }
}
```

#### Update User
```
PATCH /api/users/:phone
Authorization: Bearer TOKEN
Content-Type: application/json

Request Body:
{
  "questionCount": 6
}

Response (200):
{
  "success": true,
  "user": {...}
}
```

#### Increment Question Count
```
POST /api/users/:phone/increment-questions
Authorization: Bearer TOKEN

Response (200):
{
  "success": true,
  "questionCount": 6
}
```

### 3. Payment Integration (Razorpay)

#### Create Order
```
POST /api/payment/create-order
Authorization: Bearer TOKEN
Content-Type: application/json

Request Body:
{
  "amount": 59900, // Amount in paise (599 * 100)
  "currency": "INR",
  "phone": "9876543210",
  "plan": "premium"
}

Response (200):
{
  "success": true,
  "orderId": "order_ABC123XYZ",
  "key": "rzp_live_YOUR_KEY" // Razorpay key
}
```

**Implementation Notes:**
- Use Razorpay Node.js SDK
- Create order using `razorpay.orders.create()`
- Store order details in database
- Return order ID and Razorpay key to frontend

**Razorpay Setup:**
```javascript
const Razorpay = require('razorpay');

const razorpay = new Razorpay({
  key_id: process.env.RAZORPAY_KEY_ID,
  key_secret: process.env.RAZORPAY_KEY_SECRET
});

// Create order
const order = await razorpay.orders.create({
  amount: amount, // in paise
  currency: 'INR',
  receipt: `receipt_${phone}_${Date.now()}`,
  notes: {
    phone: phone,
    plan: plan
  }
});
```

#### Verify Payment
```
POST /api/payment/verify
Authorization: Bearer TOKEN
Content-Type: application/json

Request Body:
{
  "razorpay_order_id": "order_ABC123XYZ",
  "razorpay_payment_id": "pay_XYZ789ABC",
  "razorpay_signature": "signature_hash",
  "phone": "9876543210",
  "plan": "premium"
}

Response (200):
{
  "success": true,
  "subscription": {
    "active": true,
    "plan": "premium",
    "expiresAt": "2024-03-01T00:00:00Z"
  }
}

Response (400):
{
  "success": false,
  "error": "Invalid signature"
}
```

**Implementation Notes:**
- Verify Razorpay signature using crypto
```javascript
const crypto = require('crypto');

const generateSignature = (orderId, paymentId) => {
  return crypto
    .createHmac('sha256', process.env.RAZORPAY_KEY_SECRET)
    .update(`${orderId}|${paymentId}`)
    .digest('hex');
};

const isValidSignature = (orderId, paymentId, signature) => {
  const expectedSignature = generateSignature(orderId, paymentId);
  return expectedSignature === signature;
};
```
- Update user subscription in database
- Calculate expiry date based on plan
- Store payment record in user's payment history

## Environment Variables Required

```env
# MSG91 OTP Service
MSG91_AUTH_KEY=479172ACqG96156921bfa2P1
MSG91_WIDGET_ID=356b766d504d313834363437

# Razorpay
RAZORPAY_KEY_ID=rzp_test_YOUR_KEY_ID
RAZORPAY_KEY_SECRET=your_secret_key

# JWT (Optional)
JWT_SECRET=your_secret_key
JWT_EXPIRY=7d

# Database
MONGODB_URI=mongodb://localhost:27017/polysee
# OR
DATABASE_URL=postgres://user:pass@localhost:5432/polysee
```

## Integration Steps

1. **Install Dependencies:**
```bash
npm install razorpay crypto jsonwebtoken node-fetch
```

2. **Initialize Razorpay:**
- Sign up at https://razorpay.com
- Get API keys from Dashboard
- Add to environment variables

3. **MSG91 Setup (Already Done):**
- ✅ Widget ID: 356b766d504d313834363437
- ✅ Auth Key: 479172ACqG96156921bfa2P1
- ✅ Frontend widget integrated
- Backend only needs to verify tokens

4. **Create Database Tables/Collections:**
- Implement user schema
- Add indexes on phone field
- Set up payment history tracking

5. **Implement API Routes:**
- Create route handlers for all endpoints
- Add MSG91 token verification
- Add validation middleware
- Add authentication middleware
- Add error handling

6. **Test Authentication Flow:**
- MSG91 handles OTP sending/verification
- Backend verifies access token
- Test with real phone number

7. **Test Payment Flow:**
- Use Razorpay test mode
- Test card: 4111 1111 1111 1111
- Any CVV, future expiry date

## Security Considerations

1. **MSG91 OTP Security:**
   - MSG91 handles OTP generation and validation
   - Always verify access token on backend
   - Never trust frontend verification alone
   - Rate limiting handled by MSG91

2. **Payment Security:**
   - Always verify signature on backend
   - Never trust frontend payment status
   - Log all payment attempts
   - Implement webhook for payment status

3. **Data Protection:**
   - Hash sensitive data
   - Use HTTPS only
   - Validate all inputs
   - Implement CORS properly

4. **Authentication:**
   - Use JWT with short expiry
   - Implement token refresh
   - Validate tokens on protected routes
   - Hash phone numbers in logs

## Webhook Setup (Optional but Recommended)

```
POST /api/webhooks/razorpay
Content-Type: application/json

Razorpay will send payment updates to this endpoint.
Verify webhook signature and update subscription status.
```

This ensures payment status is updated even if user closes browser.

## Testing

Use Postman or similar tool to test all endpoints before frontend integration.

Test scenarios:
1. New user OTP flow
2. Existing user login
3. Free user reaching question limit
4. Payment flow (test mode)
5. Subscription expiry
6. Failed payment handling
