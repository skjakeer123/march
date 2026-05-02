import React, { useState } from 'react';
import { PAYMENT_PRICING } from '../../utils/constants';
import { API_BASE_URL } from '../../utils/config';

const SubscriptionModal = ({ isOpen, onClose, user }) => {
  const [isProcessing, setIsProcessing] = useState(false);

  if (!isOpen) return null;

  const handlePaymentClick = async () => {
    setIsProcessing(true);

    try {
      // Get user ID and phone
      const userId = user?.user?.id || user?.id;
      const userPhone = user?.user?.phone || user?.phone;
      
      if (!userId && !userPhone) {
        alert('Please login to continue');
        setIsProcessing(false);
        return;
      }

      // Convert rupees to paise (₹199 = 19900 paise)
      const amountInPaise = PAYMENT_PRICING.premium.price * 100;

      // Create order on backend
      const orderResponse = await fetch(`${API_BASE_URL}/payment/create-order`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          amount: amountInPaise,
          currency: 'INR',
          user_id: userId || userPhone,
        }),
      });

      if (!orderResponse.ok) {
        throw new Error('Failed to create order');
      }

      const orderData = await orderResponse.json();

      // Initialize Razorpay
      const options = {
        key: orderData.key,
        amount: orderData.amount,
        currency: orderData.currency,
        name: 'Polysee Premium',
        description: 'Premium Plan Subscription',
        order_id: orderData.id,
        handler: async (response) => {
          // Verify payment on backend
          try {
            const verifyResponse = await fetch(`${API_BASE_URL}/payment/verify`, {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({
                razorpay_order_id: response.razorpay_order_id,
                razorpay_payment_id: response.razorpay_payment_id,
                razorpay_signature: response.razorpay_signature,
                user_id: userId || userPhone,
              }),
            });

            if (verifyResponse.ok) {
              const verifyData = await verifyResponse.json();

              // Update localStorage with new user data
              if (verifyData.user) {
                const storedUser = localStorage.getItem('user');
                if (storedUser) {
                  try {
                    const currentUser = JSON.parse(storedUser);
                    // Update the user object with premium status
                    const updatedUser = {
                      ...currentUser,
                      user: {
                        ...currentUser.user,
                        ...verifyData.user,
                        is_premium: true
                      },
                      is_premium: true
                    };
                    localStorage.setItem('user', JSON.stringify(updatedUser));
                  } catch (e) {
                    console.error('Error updating user in localStorage:', e);
                  }
                }
              }

              // Payment successful
              alert('Payment successful! Your premium subscription is now active.');
              window.location.reload(); // Reload to update subscription status
            } else {
              throw new Error('Payment verification failed');
            }
          } catch (error) {
            console.error('Payment verification error:', error);
            alert('Payment verification failed. Please contact support.');
          }
        },
        prefill: {
          contact: userPhone || '',
        },
        theme: {
          color: '#0891b2',
        },
        modal: {
          ondismiss: () => {
            setIsProcessing(false);
          },
        },
      };

      const razorpay = new window.Razorpay(options);
      razorpay.open();
    } catch (error) {
      console.error('Payment initialization error:', error);
      alert('Failed to initialize payment. Please try again.');
      setIsProcessing(false);
    }
  };

  return (
    <>
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black/40 z-[60] flex items-end sm:items-center justify-center sm:p-4"
        onClick={onClose}
      >
        {/* Modal - Bottom sheet on mobile, centered on desktop */}
        <div
          className={`
            bg-white shadow-2xl w-full overflow-hidden relative z-[61]
            sm:rounded-2xl sm:max-w-lg sm:max-h-[90vh]
            rounded-t-2xl max-h-[90vh]
            animate-slideUp sm:animate-fadeIn
          `}
          onClick={(e) => e.stopPropagation()}
        >
          {/* Drag Handle - Mobile only */}
          <div className="sm:hidden flex justify-center pt-3 pb-1">
            <div className="w-10 h-1 bg-gray-300 rounded-full" />
          </div>

          {/* Header */}
          <div className="sticky top-0 bg-white border-b border-gray-200 px-4 sm:px-6 py-3 sm:py-4 flex items-center justify-between">
            <h2 className="text-xl sm:text-2xl font-bold text-gray-900">Upgrade to Premium</h2>
            <button
              onClick={onClose}
              className="p-2.5 rounded-full transition-all duration-200 hover:bg-gray-100/80 active:bg-gray-200 min-w-[44px] min-h-[44px] flex items-center justify-center"
              aria-label="Close modal"
            >
              <svg className="w-5 h-5 text-gray-400 hover:text-gray-600 transition-colors" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>

          {/* Content - No scrolling needed */}
          <div className="p-3 sm:p-4">
            <div className="max-w-xl mx-auto">
              {/* Premium Plan - Centered and Featured */}
              <div className="relative border-2 border-cyan-500 rounded-2xl p-4 sm:p-6 bg-gradient-to-br from-cyan-50 to-blue-50 shadow-xl">
                <div className="absolute -top-3 left-1/2 -translate-x-1/2">
                  <span className="bg-gradient-to-r from-cyan-500 to-blue-500 text-white px-4 py-1 rounded-full text-sm font-semibold">
                    RECOMMENDED
                  </span>
                </div>

                <div className="text-center mb-4">
                  <h3 className="text-lg sm:text-xl font-bold text-gray-900 mb-2">Premium Plan</h3>
                  <div className="flex items-baseline justify-center">
                    <span className="text-3xl sm:text-4xl font-bold bg-gradient-to-r from-cyan-600 to-blue-600 bg-clip-text text-transparent">₹199</span>
                    <span className="text-gray-500 ml-2">/month</span>
                  </div>
                </div>

                <ul className="space-y-3 mb-4">
                  <li className="flex items-start">
                    <svg className="w-5 h-5 text-cyan-500 mr-2 mt-0.5 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                    </svg>
                    <span className="text-gray-700 text-sm sm:text-base">Unlimited policy comparisons</span>
                  </li>
                  <li className="flex items-start">
                    <svg className="w-5 h-5 text-cyan-500 mr-2 mt-0.5 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                    </svg>
                    <span className="text-gray-700 text-sm sm:text-base">AI-powered policy insights</span>
                  </li>
                  <li className="flex items-start">
                    <svg className="w-5 h-5 text-cyan-500 mr-2 mt-0.5 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                    </svg>
                    <span className="text-gray-700 text-sm sm:text-base">Detailed policy analysis</span>
                  </li>
                  <li className="flex items-start">
                    <svg className="w-5 h-5 text-cyan-500 mr-2 mt-0.5 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                    </svg>
                    <span className="text-gray-700 text-sm sm:text-base">Save & track policies</span>
                  </li>
                  <li className="flex items-start">
                    <svg className="w-5 h-5 text-cyan-500 mr-2 mt-0.5 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                    </svg>
                    <span className="text-gray-700 text-sm sm:text-base">Priority customer support</span>
                  </li>
                </ul>

                <button
                  onClick={handlePaymentClick}
                  disabled={isProcessing}
                  className="w-full py-3 px-4 bg-gradient-to-r from-cyan-500 to-blue-500 text-white rounded-lg font-semibold hover:from-cyan-600 hover:to-blue-600 transition-all transform hover:scale-[1.02] disabled:opacity-50 disabled:cursor-not-allowed disabled:transform-none"
                >
                  {isProcessing ? (
                    <span className="flex items-center justify-center">
                      <svg className="animate-spin -ml-1 mr-3 h-5 w-5 text-white" fill="none" viewBox="0 0 24 24">
                        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                      </svg>
                      Processing...
                    </span>
                  ) : (
                    'Upgrade to Premium - ₹199'
                  )}
                </button>

                <p className="text-xs text-gray-500 text-center mt-3">
                  Secure payment via Razorpay • Cancel anytime
                </p>
              </div>
            </div>

            {/* Additional Info - Compact */}
            <div className="mt-4 p-3 bg-blue-50 rounded-lg">
              <div className="flex items-start">
                <svg className="w-4 h-4 text-blue-500 mr-2 mt-0.5 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <div className="text-xs sm:text-sm text-gray-700">
                  <p className="font-semibold">Why Premium?</p>
                  <p className="mt-1">Get AI-powered advice and compare unlimited policies.</p>
                </div>
              </div>
            </div>

            {/* Safe area padding for mobile */}
            <div className="h-4 sm:hidden" />
          </div>
        </div>
      </div>

      {/* Animation styles */}
      <style jsx>{`
        @keyframes slideUp {
          from {
            opacity: 0;
            transform: translateY(100%);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }
        @keyframes fadeIn {
          from {
            opacity: 0;
            transform: scale(0.95);
          }
          to {
            opacity: 1;
            transform: scale(1);
          }
        }
        .animate-slideUp {
          animation: slideUp 0.3s ease-out;
        }
        .animate-fadeIn {
          animation: fadeIn 0.2s ease-out;
        }
      `}</style>
    </>
  );
};

export default SubscriptionModal;
