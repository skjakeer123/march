# Integration Guide for Authentication & Payment Features

This guide explains how to integrate the new authentication and payment features into your existing application.

## Files Created

### Context & Hooks
- ✅ `/ui/src/context/AuthContext.js` - User authentication state management
- ✅ `/ui/src/hooks/usePaymentGate.js` - Payment gating logic

### Components
- ✅ `/ui/src/components/auth/OTPLogin.jsx` - OTP login modal
- ✅ `/ui/src/components/payment/RazorpayPayment.jsx` - Payment modal
- ✅ `/ui/src/components/common/UserProfile.jsx` - User profile dropdown

### Documentation
- ✅ `BACKEND_API_SPEC.md` - Backend API specifications
- ✅ `INTEGRATION_GUIDE.md` - This file

## Step 1: Wrap App with AuthProvider

**File: `/ui/src/index.js` or `/ui/src/App.js`**

```javascript
import React from 'react';
import ReactDOM from 'react-dom/client';
import './index.css';
import App from './App';
import { AuthProvider } from './context/AuthContext';

const root = ReactDOM.createRoot(document.getElementByld('root'));
root.render(
  <React.StrictMode>
    <AuthProvider>
      <App />
    </AuthProvider>
  </React.StrictMode>
);
```

## Step 2: Add Razorpay Script

**File: `/ui/public/index.html`**

Add this script tag in the `<head>` section:

```html
<script src="https://checkout.razorpay.com/v1/checkout.js"></script>
```

## Step 3: Update TopBar Component

**File: `/ui/src/components/common/TopBar.jsx`**

Add UserProfile component and OTP login:

```javascript
import React, { useRef, useState } from 'react';
import Button from './Button';
import { useStickyHeader } from '../../hooks/useStickyHeader';
import UserProfile from './UserProfile';
import OTPLogin from '../auth/OTPLogin';
import { useAuth } from '../../context/AuthContext';

const TopBar = ({
  // ... existing props
}) => {
  const headerRef = useRef(null);
  const [showLoginModal, setShowLoginModal] = useState(false);
  const { isAuthenticated } = useAuth();
  
  useStickyHeader({ elRef: headerRef });

  return (
    <>
      <div
        ref={headerRef}
        className="fixed top-0 left-0 right-0 p-3 sm:p-4 backdrop-blur-xl bg-gradient-to-r from-cyan-600 via-blue-600 to-cyan-600 border-b border-white/20 shadow-lg text-sm text-white flex items-center z-50 w-full transition-transform duration-300 ease-in-out"
        aria-label="Top navigation"
      >
        {/* ... existing navbar content ... */}

        {/* Right side buttons */}
        <div className="flex items-center space-x-2 ml-auto">
          {/* ... existing buttons (FAQ, About Us, etc.) ... */}

          {/* Replace Login/SignUp buttons with UserProfile or Login */}
          {isAuthenticated ? (
            <UserProfile />
          ) : (
            showAuthButtons && (
              <>
                <Button
                  onClick={() => setShowLoginModal(true)}
                  className="px-3 py-1.5 sm:px-4 sm:py-2 text-white hover:bg-white/20 backdrop-blur-sm rounded-lg transition-all duration-200 text-xs sm:text-sm font-medium"
                >
                  Login
                </Button>
              </>
            )
          )}
        </div>
      </div>

      {/* Login Modal */}
      {showLoginModal && (
        <OTPLogin
          onClose={() => setShowLoginModal(false)}
          onLoginSuccess={() => {
            // Optional: Add any post-login actions
            console.log('Login successful!');
          }}
        />
      )}
    </>
  );
};

export default TopBar;
```

## Step 4: Update App.js with Payment Gates

**File: `/ui/src/App.js`**

Add payment modal state and gating logic:

```javascript
import React, { useState, useEffect } from 'react';
import { useAuth } from './context/AuthContext';
import { usePaymentGate } from './hooks/usePaymentGate';
import RazorpayPayment from './components/payment/RazorpayPayment';
import OTPLogin from './components/auth/OTPLogin';

function App() {
  // ... existing state ...

  const { isAuthenticated } = useAuth();
  const { gatedAction } = usePaymentGate();
  
  const [showPaymentModal, setShowPaymentModal] = useState(false);
  const [showLoginModal, setShowLoginModal] = useState(false);
  const [paymentReason, setPaymentReason] = useState('subscription');

  // Listen for payment modal events from UserProfile
  useEffect(() => {
    const handleOpenPayment = (event) => {
      setPaymentReason(event.detail?.reason || 'subscription');
      setShowPaymentModal(true);
    };

    window.addEventListener('openPaymentModal', handleOpenPayment);
    return () => window.removeEventListener('openPaymentModal', handleOpenPayment);
  }, []);

  // ... existing functions ...

  // Modified: Get Advice with payment gate
  const handleGetAdviceClick = () => {
    gatedAction(
      'get_advice',
      () => {
        // Original get advice logic
        setShowMenuSidePanel(false);
        // ... rest of get advice logic
      },
      (reason, message) => {
        if (reason === 'login') {
          setShowLoginModal(true);
        } else {
          setPaymentReason('feature_locked');
          setShowPaymentModal(true);
        }
      }
    );
  };

  // Modified: Compare policies with payment gate
  const handleCompareClick = () => {
    gatedAction(
      'compare_policies',
      () => {
        // Original compare logic
        if (policiesToCompare.length === 2) {
          setShowComparisonSidePanel(true);
          setShowMenuSidePanel(false);
        }
      },
      (reason, message) => {
        if (reason === 'login') {
          setShowLoginModal(true);
        } else {
          setPaymentReason('feature_locked');
          setShowPaymentModal(true);
        }
      }
    );
  };

  // Modified: Chat message handling with question tracking
  const handleChatMessage = async (message) => {
    gatedAction(
      'ask_question',
      async () => {
        // Original chat message logic
        // ... your existing chat logic here ...
      },
      (reason, message) => {
        if (reason === 'login') {
          setShowLoginModal(true);
        } else if (reason === 'questions_exceeded') {
          setPaymentReason('questions');
          setShowPaymentModal(true);
        }
      }
    );
  };

  return (
    <div className="App">
      {/* ... existing app structure ... */}

      {/* Payment Modal */}
      {showPaymentModal && (
        <RazorpayPayment
          onClose={() => setShowPaymentModal(false)}
          onSuccess={() => {
            setShowPaymentModal(false);
            alert('Payment successful! You can now access all features.');
          }}
          reason={paymentReason}
        />
      )}

      {/* Login Modal */}
      {showLoginModal && (
        <OTPLogin
          onClose={() => setShowLoginModal(false)}
          onLoginSuccess={() => setShowLoginModal(false)}
        />
      )}
    </div>
  );
}

export default App;
```

## Step 5: Update PolicyAdvisorChat Component

**File: `/ui/src/components/chat/PolicyAdvisorChat.jsx`**

Add question tracking to chat:

```javascript
import { useAuth } from '../../context/AuthContext';
import { usePaymentGate } from '../../hooks/usePaymentGate';

const PolicyAdvisorChat = ({...props}) => {
  const { isAuthenticated } = useAuth();
  const { gatedAction, freeQuestionsRemaining } = usePaymentGate();

  const handleSendMessage = async (message) => {
    gatedAction(
      'ask_question',
      async () => {
        // Existing message sending logic
        await sendMessageToAPI(message);
      },
      (reason, message) => {
        // Show appropriate modal based on reason
        if (reason === 'login') {
          props.onLoginRequired?.();
        } else if (reason === 'questions_exceeded') {
          props.onPaymentRequired?.('questions');
        }
      }
    );
  };

  return (
    <div className="chat-container">
      {/* Show remaining questions banner for free users */}
      {isAuthenticated && !isSubscribed && (
        <div className="bg-amber-50 border border-amber-200 rounded-lg p-3 mb-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-2">
              <svg className="w-5 h-5 text-amber-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
              </svg>
              <span className="text-sm font-medium text-amber-800">
                {freeQuestionsRemaining} free questions remaining
              </span>
            </div>
            <button
              onClick={() => props.onPaymentRequired?.('upgrade')}
              className="text-xs px-3 py-1 bg-gradient-to-r from-cyan-600 to-blue-600 text-white rounded-full hover:shadow-lg transition-all duration-300"
            >
              Upgrade
            </button>
          </div>
        </div>
      )}

      {/* Rest of your chat component */}
    </div>
  );
};
```

## Step 6: Reduce Navbar Width in Chat Window

**File: `/ui/src/components/common/TopBar.jsx`**

Update the header div to be narrower in chat screen:

```javascript
<div
  ref={headerRef}
  className={`fixed top-0 left-0 right-0 p-3 sm:p-4 backdrop-blur-xl bg-gradient-to-r from-cyan-600 via-blue-600 to-cyan-600 border-b border-white/20 shadow-lg text-sm text-white flex items-center z-50 w-full transition-transform duration-300 ease-in-out ${
    isChatScreen ? 'sm:px-2' : ''
  }`}
  aria-label="Top navigation"
>
```

And update title/logo sizing:

```javascript
<span className={`font-bold bg-gradient-to-r from-purple-200 to-cyan-200 bg-clip-text text-transparent transition-all duration-300 ${
  isChatScreen ? 'text-base sm:text-lg' : 'text-lg sm:text-xl'
}`}>
  {title || 'Polysee'}
</span>
```

## Step 7: Environment Variables

Create **`/ui/.env`** file:

```env
# Razorpay (these will be passed from backend)
REACT_APP_RAZORPAY_KEY_ID=rzp_test_YOUR_KEY_ID

# API Base URLs (if not already defined)
REACT_APP_API_BASE_URL=http://localhost:5000
```

## Step 8: Testing Checklist

### Frontend Testing:
- [ ] Login with OTP works
- [ ] User profile shows in navbar after login
- [ ] Free users see question counter
- [ ] Payment modal opens when limit reached
- [ ] Payment modal opens for Get Advice/Compare (non-subscribed users)
- [ ] Razorpay checkout opens
- [ ] After payment, subscription updates
- [ ] Logout works correctly
- [ ] Navbar is narrower in chat window

### Backend Testing (After implementation):
- [ ] OTP sent successfully via SMS
- [ ] OTP verification works
- [ ] User created on first login
- [ ] Razorpay order created
- [ ] Payment signature verified
- [ ] Subscription updated in database
- [ ] Question count increments
- [ ] Subscription expiry enforced

## Step 9: Next Steps

1. **Implement Backend APIs** (see BACKEND_API_SPEC.md)
2. **Set up Razorpay Account**
   - Sign up at https://razorpay.com
   - Get test API keys
   - Add webhooks (optional but recommended)

3. **Set up SMS Service**
   - Choose provider (Twilio recommended)
   - Get API credentials
   - Implement OTP sending

4. **Update API endpoints in components**
   - Replace `/api/*` with your actual backend URLs
   - Update fetch calls with proper authentication

5. **Test in production**
   - Switch to Razorpay live keys
   - Test payment flow thoroughly
   - Monitor for errors

## Important Notes

1. **Security:**
   - Never expose Razorpay secret key in frontend
   - Always verify payments on backend
   - Use HTTPS in production

2. **UX:**
   - Show loading states during OTP/payment
   - Display clear error messages
   - Provide feedback for all actions

3. **State Management:**
   - AuthContext persists user in localStorage
   - Clear localStorage on logout
   - Handle token expiry gracefully

4. **Mobile Responsiveness:**
   - All modals are mobile-friendly
   - OTP inputs work on mobile
   - Razorpay supports mobile payments

## Support

If you encounter issues:
1. Check browser console for errors
2. Verify backend API responses
3. Test with Razorpay test cards
4. Check CORS configuration

## Demo Credentials

**Test Phone:** Any 10-digit number starting with 6-9
**Test OTP:** 123456 (configure in backend)
**Test Card:** 4111 1111 1111 1111
**CVV:** Any 3 digits
**Expiry:** Any future date

---

🎉 **Implementation complete!** Follow the steps above to integrate all features into your application.
