import React from 'react';
import { PAYMENT_PRICING } from '../../utils/constants';

const PaymentInfo = ({ onUpgrade, onBack }) => {
  const premiumPlan = PAYMENT_PRICING.premium;

  return (
    <div className="flex flex-col min-h-full max-h-screen bg-gradient-to-br from-cyan-50 to-blue-50 w-full max-w-5xl mx-auto rounded-xl shadow-lg border border-gray-200 overflow-y-auto">
      {/* Header */}
      <div className="p-4 sm:p-6 border-b border-gray-200 bg-white flex items-center">
        {onBack && (
          <button 
            onClick={onBack}
            className="p-2 mr-4 text-gray-600 hover:bg-gray-200 rounded-full transition-colors duration-200"
            aria-label="Go back"
          >
            <svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
            </svg>
          </button>
        )}
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-gray-800">Upgrade to Premium</h1>
          <p className="text-sm text-gray-600 mt-1">Unlock unlimited access to all features</p>
        </div>
      </div>
      
      {/* Content */}
      <div className="flex-grow p-4 sm:p-8">
        {/* Hero Section */}
        <div className="bg-gradient-to-r from-cyan-600 to-blue-600 rounded-2xl p-8 text-white mb-8 shadow-xl">
          <div className="text-center">
            <h2 className="text-3xl sm:text-4xl font-bold mb-2">Premium Plan</h2>
            <p className="text-cyan-100 mb-6">Complete access to Polysee's AI-powered insurance advisor</p>
            <div className="flex items-baseline justify-center gap-2">
              <span className="text-5xl sm:text-6xl font-bold">₹{premiumPlan.price}</span>
              <span className="text-xl text-cyan-100">/month</span>
            </div>
            <p className="text-sm text-cyan-100 mt-2">Billed monthly • Cancel anytime</p>
          </div>
        </div>

        {/* Features Grid */}
        <div className="grid md:grid-cols-2 gap-6 mb-8">
          {/* Feature Card 1 */}
          <div className="bg-white rounded-xl p-6 shadow-md hover:shadow-lg transition-shadow duration-200">
            <div className="flex items-start">
              <div className="flex-shrink-0">
                <div className="flex items-center justify-center h-12 w-12 rounded-xl bg-cyan-100 text-cyan-600">
                  <svg className="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                </div>
              </div>
              <div className="ml-4">
                <h3 className="text-lg font-semibold text-gray-800 mb-2">Unlimited Comparisons</h3>
                <p className="text-gray-600 text-sm">
                  Compare as many policies as you want with no restrictions. Make informed decisions at your own pace.
                </p>
              </div>
            </div>
          </div>

          {/* Feature Card 2 */}
          <div className="bg-white rounded-xl p-6 shadow-md hover:shadow-lg transition-shadow duration-200">
            <div className="flex items-start">
              <div className="flex-shrink-0">
                <div className="flex items-center justify-center h-12 w-12 rounded-xl bg-blue-100 text-blue-600">
                  <svg className="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
                  </svg>
                </div>
              </div>
              <div className="ml-4">
                <h3 className="text-lg font-semibold text-gray-800 mb-2">AI-Powered Insights</h3>
                <p className="text-gray-600 text-sm">
                  Get personalized recommendations powered by advanced AI that understands your unique needs.
                </p>
              </div>
            </div>
          </div>

          {/* Feature Card 3 */}
          <div className="bg-white rounded-xl p-6 shadow-md hover:shadow-lg transition-shadow duration-200">
            <div className="flex items-start">
              <div className="flex-shrink-0">
                <div className="flex items-center justify-center h-12 w-12 rounded-xl bg-green-100 text-green-600">
                  <svg className="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z" />
                  </svg>
                </div>
              </div>
              <div className="ml-4">
                <h3 className="text-lg font-semibold text-gray-800 mb-2">Expert Chat Support</h3>
                <p className="text-gray-600 text-sm">
                  Access our AI policy advisor anytime. Ask questions and get instant, detailed answers.
                </p>
              </div>
            </div>
          </div>

          {/* Feature Card 4 */}
          <div className="bg-white rounded-xl p-6 shadow-md hover:shadow-lg transition-shadow duration-200">
            <div className="flex items-start">
              <div className="flex-shrink-0">
                <div className="flex items-center justify-center h-12 w-12 rounded-xl bg-purple-100 text-purple-600">
                  <svg className="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 21a4 4 0 01-4-4V5a2 2 0 012-2h4a2 2 0 012 2v12a4 4 0 01-4 4zm0 0h12a2 2 0 002-2v-4a2 2 0 00-2-2h-2.343M11 7.343l1.657-1.657a2 2 0 012.828 0l2.829 2.829a2 2 0 010 2.828l-8.486 8.485M7 17h.01" />
                  </svg>
                </div>
              </div>
              <div className="ml-4">
                <h3 className="text-lg font-semibold text-gray-800 mb-2">Detailed Analysis</h3>
                <p className="text-gray-600 text-sm">
                  Deep dive into policy features, exclusions, and fine print with comprehensive breakdowns.
                </p>
              </div>
            </div>
          </div>

          {/* Feature Card 5 */}
          <div className="bg-white rounded-xl p-6 shadow-md hover:shadow-lg transition-shadow duration-200">
            <div className="flex items-start">
              <div className="flex-shrink-0">
                <div className="flex items-center justify-center h-12 w-12 rounded-xl bg-yellow-100 text-yellow-600">
                  <svg className="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 5a2 2 0 012-2h10a2 2 0 012 2v16l-7-3.5L5 21V5z" />
                  </svg>
                </div>
              </div>
              <div className="ml-4">
                <h3 className="text-lg font-semibold text-gray-800 mb-2">Save & Track</h3>
                <p className="text-gray-600 text-sm">
                  Save your favorite policies and track your comparison history across sessions.
                </p>
              </div>
            </div>
          </div>

          {/* Feature Card 6 */}
          <div className="bg-white rounded-xl p-6 shadow-md hover:shadow-lg transition-shadow duration-200">
            <div className="flex items-start">
              <div className="flex-shrink-0">
                <div className="flex items-center justify-center h-12 w-12 rounded-xl bg-red-100 text-red-600">
                  <svg className="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
                  </svg>
                </div>
              </div>
              <div className="ml-4">
                <h3 className="text-lg font-semibold text-gray-800 mb-2">Priority Support</h3>
                <p className="text-gray-600 text-sm">
                  Get priority access to new features and dedicated customer support when you need it.
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* CTA Section */}
        <div className="bg-white rounded-2xl p-8 shadow-lg border-2 border-cyan-100">
          <div className="text-center">
            <h3 className="text-2xl font-bold text-gray-800 mb-3">Ready to get started?</h3>
            <p className="text-gray-600 mb-6 max-w-2xl mx-auto">
              Join thousands of users making smarter insurance decisions with our AI-powered platform. 
              Start your premium subscription today and unlock all features.
            </p>
            
            <div className="flex flex-col sm:flex-row gap-4 justify-center items-center max-w-md mx-auto">
              <button
                onClick={onUpgrade}
                className="w-full sm:w-auto px-8 py-4 bg-gradient-to-r from-cyan-600 to-blue-600 text-white font-semibold rounded-lg shadow-md hover:shadow-xl transform hover:-translate-y-0.5 transition-all duration-200"
              >
                Upgrade Now - ₹{premiumPlan.price}
              </button>
              {onBack && (
                <button
                  onClick={onBack}
                  className="w-full sm:w-auto px-8 py-4 border-2 border-gray-300 text-gray-700 font-semibold rounded-lg hover:bg-gray-50 transition-colors duration-200"
                >
                  Maybe Later
                </button>
              )}
            </div>

            <div className="mt-6 flex items-center justify-center gap-4 text-sm text-gray-500">
              <div className="flex items-center">
                <svg className="w-4 h-4 mr-1 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                </svg>
                Secure payment
              </div>
              <div className="flex items-center">
                <svg className="w-4 h-4 mr-1 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                </svg>
                Cancel anytime
              </div>
              <div className="flex items-center">
                <svg className="w-4 h-4 mr-1 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                </svg>
                30-day access
              </div>
            </div>
          </div>
        </div>

        {/* FAQ Section */}
        <div className="mt-8 bg-white rounded-xl p-6 shadow-md">
          <h3 className="text-xl font-bold text-gray-800 mb-4">Frequently Asked Questions</h3>
          <div className="space-y-4">
            <div>
              <h4 className="font-semibold text-gray-800 mb-1">What payment methods do you accept?</h4>
              <p className="text-sm text-gray-600">We accept all major credit/debit cards, UPI, and net banking through our secure payment partner Razorpay.</p>
            </div>
            <div>
              <h4 className="font-semibold text-gray-800 mb-1">Can I cancel my subscription?</h4>
              <p className="text-sm text-gray-600">Yes, you can cancel anytime. Your access will continue until the end of your current billing period.</p>
            </div>
            <div>
              <h4 className="font-semibold text-gray-800 mb-1">Is my payment information secure?</h4>
              <p className="text-sm text-gray-600">Absolutely. We use industry-standard encryption and never store your payment details. All transactions are processed securely through Razorpay.</p>
            </div>
            <div>
              <h4 className="font-semibold text-gray-800 mb-1">What happens after 30 days?</h4>
              <p className="text-sm text-gray-600">Your subscription is valid for 30 days. After that, you'll need to renew to continue accessing premium features.</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default PaymentInfo;
