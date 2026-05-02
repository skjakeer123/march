import React, { useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import Button from '../common/Button';

const RazorpayPayment = ({ onClose, onSuccess, reason = 'subscription' }) => {
  const [loading, setLoading] = useState(false);
  const { user, updateUser } = useAuth();

  const PLANS = {
    basic: {
      name: 'Basic Plan',
      price: 299,
      features: [
        'Unlimited general questions',
        'Compare up to 5 policies',
        'Basic policy recommendations',
        '30 days validity',
      ],
    },
    premium: {
      name: 'Premium Plan',
      price: 599,
      features: [
        'Everything in Basic',
        'Unlimited policy comparisons',
        'Advanced AI recommendations',
        'Get personalized advice',
        'Priority support',
        '90 days validity',
      ],
    },
  };

  const handlePayment = async (plan) => {
    setLoading(true);

    try {
      // Step 1: Create order on backend
      const orderResponse = await fetch('/api/payment/create-order', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          amount: PLANS[plan].price * 100, // Amount in paise
          currency: 'INR',
          user_id: user?.user?.id,
        }),
      });

      if (!orderResponse.ok) {
        throw new Error('Failed to create order');
      }

      const { id, key } = await orderResponse.json();

      // Step 2: Initialize Razorpay
      const options = {
        key: key,
        amount: PLANS[plan].price * 100,
        currency: 'INR',
        name: 'Polysee Insurance',
        description: PLANS[plan].name,
        order_id: id,
        handler: async function (response) {
          // Step 3: Verify payment on backend
          try {
            const verifyResponse = await fetch('/api/payment/verify', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({
                razorpay_order_id: response.razorpay_order_id,
                razorpay_payment_id: response.razorpay_payment_id,
                razorpay_signature: response.razorpay_signature,
                user_id: user?.user?.id,
              }),
            });

            if (!verifyResponse.ok) {
              throw new Error('Payment verification failed');
            }

            const verifyData = await verifyResponse.json();

            // Update user with data from backend
            if (verifyData.user) {
              updateUser({
                user: {
                  ...user?.user,
                  ...verifyData.user,
                  is_premium: true
                },
                is_premium: true,
                subscription: {
                  active: true,
                  plan: plan,
                  expiresAt: verifyData.user.premium_expiry_date || new Date(Date.now() + (plan === 'basic' ? 30 : 90) * 24 * 60 * 60 * 1000).toISOString(),
                },
                questionCount: 0, // Reset question count
              });
            } else {
              // Fallback to old behavior
              updateUser({
                subscription: {
                  active: true,
                  plan: plan,
                  expiresAt: new Date(Date.now() + (plan === 'basic' ? 30 : 90) * 24 * 60 * 60 * 1000).toISOString(),
                },
                questionCount: 0,
              });
            }

            onSuccess?.();
            onClose();
          } catch (error) {
            console.error('Payment verification error:', error);
            alert('Payment verification failed. Please contact support.');
          }
        },
        prefill: {
          contact: user?.phone || '',
        },
        theme: {
          color: '#0891b2', // Cyan color matching app theme
        },
        modal: {
          ondismiss: function () {
            setLoading(false);
          },
        },
      };

      const razorpay = new window.Razorpay(options);
      razorpay.open();
    } catch (error) {
      console.error('Payment error:', error);
      alert('Failed to initiate payment. Please try again.');
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-2xl shadow-2xl w-full max-w-4xl p-6 sm:p-8 relative max-h-[90vh] overflow-y-auto">
        {/* Close Button */}
        <button
          onClick={onClose}
          className="absolute top-4 right-4 text-gray-400 hover:text-gray-600 transition-colors z-10"
          aria-label="Close"
        >
          <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>

        {/* Header */}
        <div className="text-center mb-8">
          <h2 className="text-3xl font-bold text-gray-800 mb-2">Choose Your Plan</h2>
          <p className="text-gray-600">
            {reason === 'questions' 
              ? 'You\'ve reached your free question limit. Upgrade to continue!' 
              : 'Unlock premium features with our subscription plans'}
          </p>
        </div>

        {/* Plans Grid */}
        <div className="grid md:grid-cols-2 gap-6">
          {Object.entries(PLANS).map(([key, plan]) => (
            <div
              key={key}
              className={`relative p-6 rounded-xl border-2 transition-all duration-300 ${
                key === 'premium'
                  ? 'border-cyan-500 bg-gradient-to-br from-cyan-50 to-blue-50 shadow-lg scale-105'
                  : 'border-gray-200 hover:border-cyan-300 hover:shadow-md'
              }`}
            >
              {key === 'premium' && (
                <div className="absolute -top-3 left-1/2 transform -translate-x-1/2 bg-gradient-to-r from-cyan-600 to-blue-600 text-white px-4 py-1 rounded-full text-sm font-semibold">
                  Recommended
                </div>
              )}

              <div className="text-center mb-4">
                <h3 className="text-2xl font-bold text-gray-800 mb-2">{plan.name}</h3>
                <div className="flex items-baseline justify-center">
                  <span className="text-4xl font-bold text-cyan-600">₹{plan.price}</span>
                  <span className="text-gray-500 ml-2">/plan</span>
                </div>
              </div>

              <ul className="space-y-3 mb-6">
                {plan.features.map((feature, index) => (
                  <li key={index} className="flex items-start">
                    <svg className="w-5 h-5 text-green-500 mt-0.5 mr-2 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                    </svg>
                    <span className="text-gray-700">{feature}</span>
                  </li>
                ))}
              </ul>

              <Button
                onClick={() => handlePayment(key)}
                disabled={loading}
                className={`w-full py-3 rounded-lg font-semibold transition-all duration-300 ${
                  key === 'premium'
                    ? 'bg-gradient-to-r from-cyan-600 to-blue-600 text-white hover:shadow-xl'
                    : 'bg-gray-100 text-gray-800 hover:bg-gray-200'
                }`}
              >
                {loading ? 'Processing...' : 'Choose Plan'}
              </Button>
            </div>
          ))}
        </div>

        {/* Payment Info */}
        <div className="mt-8 p-4 bg-gray-50 rounded-lg">
          <div className="flex items-start">
            <svg className="w-5 h-5 text-cyan-600 mt-0.5 mr-2 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
            </svg>
            <div className="text-sm text-gray-600">
              <p className="font-semibold mb-1">Secure Payment by Razorpay</p>
              <p>All payments are encrypted and secure. We accept UPI, Credit/Debit Cards, Net Banking, and Wallets.</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default RazorpayPayment;
