import React, { useState, useEffect, useRef } from 'react';
import {
  POLICY_FEATURES as policyFeatures,
  FALLBACK_POLICIES as fallbackPoliciesData,
  PAYMENT_PRICING,
} from './utils/constants';
import { API_BASE_URL, CHAT_API_URL, CHAT_V4_API_URL, GEMINI_API_URL } from './utils/config';
import { apiRequestJSON, withJsonBody } from './services/apiClient';
import { useAuth } from './context/AuthContext';
import TopBar from './components/common/TopBar';
import Button from './components/common/Button';
import LoadingSpinner from './components/common/LoadingSpinner';
import Modal from './components/common/Modal';
import PolicyCard from './components/policy/PolicyCard';
import HomeScreen from './components/screens/Home/HomeScreenModern';
import PolicyAdvisorChat from './components/chat/PolicyAdvisorChat';
import UserProfileModal from './components/auth/UserProfileModal';
import PolicyListingScreen from './components/screens/PolicyListing/PolicyListingScreen';
import AboutUs from './components/screens/AboutUs/AboutUs';
import PaymentInfo from './components/payment/PaymentInfo';
import SubscriptionModal from './components/payment/SubscriptionModal';
import PricingPage from './components/screens/Pricing/PricingPage';
import PromptEditor from './components/screens/PromptEditor/PromptEditor';
import FeedbackModal from './components/common/FeedbackModal';

// ============================================================================
// API Integration
// ============================================================================

// Log the API URL for debugging
console.log('🔗 API Base URL:', API_BASE_URL);

// API Service Functions
const fetchPoliciesFromAPI = async () => {
  try {
    console.log('📡 Fetching policies from:', `${API_BASE_URL}/policies?limit=100`);
    const data = await apiRequestJSON(`${API_BASE_URL}/policies?limit=100`, {}, { retries: 2 });
    // API returns array directly: [...]
    return Array.isArray(data) ? data : [];
  } catch (error) {
    console.error('Error fetching policies:', error);
    return [];
  }
};

// New unified chat API with intent-based routing
const chatWithAI = async (question, policyIds = [], chatHistory = [], config = {}, userId = null) => {
  try {
    // Use longer timeout for comparison requests (2+ policies)
    const isComparison = policyIds.length >= 2;
    const timeout = config.timeout || (isComparison ? 60000 : 30000); // 60s for comparisons, 30s for others
    
    if (isComparison) {
      console.log(`⏱️ Using extended timeout (${timeout/1000}s) for ${policyIds.length} policy comparison`);
    }
    
    const data = await apiRequestJSON(
      CHAT_API_URL,
      withJsonBody({
        question,
        policy_ids: policyIds,
        chat_history: chatHistory,
        user_id: userId
      }),
      { retries: 2, timeout }
    );
    return {
      response: data.response,
      intent: data.intent,
      classification: data.classification,
      followUpQuestions: data.follow_up_questions || [],
      comparisonType: data.comparison_type,
      individualAnswers: data.individual_answers,
      data: data.data,
      policyName: data.policy_name,
      providerName: data.provider_name,
      openPolicyFeatures: data.open_policy_features || false
    };
  } catch (error) {
    console.error('Error calling Chat API:', error);
    throw error;
  }
};

// V4 chat API with clarification support
const chatWithAI_v4 = async (question, policyIds = [], chatHistory = [], config = {}, userId = null) => {
  try {
    const isComparison = policyIds.length >= 2;
    const timeout = config.timeout || (isComparison ? 60000 : 30000);

    const data = await apiRequestJSON(
      CHAT_V4_API_URL,
      withJsonBody({
        question,
        policy_ids: policyIds,
        chat_history: chatHistory,
        user_id: userId
      }),
      { retries: 2, timeout }
    );
    return {
      response: data.response,
      intent: data.intent,
      classification: data.classification,
      followUpQuestions: data.follow_up_questions || [],
      comparisonType: data.comparison_type,
      individualAnswers: data.individual_answers,
      data: data.data,
      policyName: data.policy_name,
      providerName: data.provider_name,
      openPolicyFeatures: data.open_policy_features || false,
      // V4 clarification fields
      isClarification: data.is_clarification || false,
      suggestedQuestions: data.suggested_questions || [],
      clarification: data.clarification || null,
    };
  } catch (error) {
    console.error('Error calling Chat V4 API:', error);
    throw error;
  }
};

const askGeminiQuestion = async (policy, question, chatHistory = []) => {
  try {
    const data = await apiRequestJSON(
      GEMINI_API_URL,
      withJsonBody({
        policy_id: policy.id,
        policy_name: policy.name,
        policy_company: policy.company,
        product_uin: policy.product_uin,
        question,
        chat_history: chatHistory,
        model: 'gemini-2.5-pro',
      }),
      { retries: 1, timeout: 30000 } // 30s timeout for policy questions
    );
    return {
      response: data.response,
      followUpQuestions: data.follow_up_questions || []
    };
  } catch (error) {
    console.error('Error calling Gemini API:', error);
    throw error;
  }
};

// ScreenWrapper Component - Provides consistent padding and centering for screens
const ScreenWrapper = ({ children, isCentered = false, maxWidthClass = 'max-w-md', backgroundColor = 'bg-white' }) => (
  <div className={`flex flex-col flex-grow w-full rounded-xl shadow-lg border border-gray-200 p-4 sm:p-6 md:p-8 ${maxWidthClass} mx-auto ${isCentered ? 'justify-center items-center' : ''} ${backgroundColor}`}>
    {children}
  </div>
);
// SignUpScreen Component - User registration page
const SignUpScreen = ({ onBack, onLoginClick }) => (
  <ScreenWrapper>
    <div className="w-full flex items-center mb-6 sm:mb-8">
      {/* Back button specific to this screen */}
      <button onClick={onBack} className="p-2 mr-4 text-gray-600 hover:bg-gray-200 rounded-full transition-colors duration-200" aria-label="Go back">
        <svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
        </svg>
      </button>
      <h1 className="text-2xl sm:text-3xl md:text-4xl font-semibold text-gray-800 text-center flex-grow">
        Sign Up
      </h1>
    </div>
    <div className="flex flex-col items-center flex-grow justify-center w-full space-y-4">
      {/* Input for Name */}
      <input
        type="text"
        placeholder="Name"
        className="w-full max-w-xs p-3 rounded-lg border border-gray-300 focus:outline-none focus:ring-2 focus:ring-cyan-400 font-inter"
        aria-label="Full name"
      />
      {/* Input for Password */}
      <input
        type="password"
        placeholder="Password"
        className="w-full max-w-xs p-3 rounded-lg border border-gray-300 focus:outline-none focus:ring-2 focus:ring-cyan-400 font-inter"
        aria-label="Password"
      />
      {/* Forgot Password link */}
      <button className="text-cyan-600 text-sm hover:underline self-end max-w-xs w-full text-right font-inter bg-transparent border-none p-0 cursor-pointer">
        Forgot Password?
      </button>
    </div>
    <div className="w-full max-w-xs flex flex-col items-center mt-6 sm:mt-8">
      <button
        className="bg-cyan-600 hover:bg-cyan-700 text-white font-bold py-3 px-8 rounded-xl shadow-lg transition duration-300 ease-in-out transform hover:scale-105 focus:outline-none focus:ring-4 focus:ring-cyan-300 w-full mb-4"
        aria-label="Sign up"
      >
        Sign Up
      </button>
      <button
        onClick={onLoginClick}
        className="bg-cyan-600 hover:bg-cyan-700 text-white font-bold py-3 px-8 rounded-xl shadow-lg transition duration-300 ease-in-out transform hover:scale-105 focus:outline-none focus:ring-4 focus:ring-cyan-300 w-full"
        aria-label="Log in"
      >
        Log in
      </button>
    </div>
  </ScreenWrapper>
);

// LoginScreen Component - OTP Login
const LoginScreen = ({ onBack, onLoginSuccess }) => {
  const [phone, setPhone] = useState('');
  const [otp, setOtp] = useState('');
  const [otpSent, setOtpSent] = useState(false);
  const [loading, setLoading] = useState(false);

  const handleSendOtp = async () => {
    if (phone.length < 10) {
      alert("Please enter a valid 10-digit mobile number");
      return;
    }
    setLoading(true);
    try {
      const response = await apiRequestJSON('/api/auth/otp/send', withJsonBody({ phone }));
      if (response.status === 'success') {
        setOtpSent(true);
        alert("OTP sent! (Use 246802 for testing)");
      }
    } catch (error) {
      console.error("OTP Send Error:", error);
      alert("Failed to send OTP. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  const handleVerifyOtp = async () => {
    if (otp.length !== 6) {
      alert("Please enter a valid 6-digit OTP");
      return;
    }
    setLoading(true);
    try {
      const response = await apiRequestJSON('/api/auth/otp/verify', withJsonBody({ phone, otp }));
      if (response.status === 'success') {
        onLoginSuccess(response.user);
      } else {
        alert(response.message || "Invalid OTP");
      }
    } catch (error) {
      console.error("OTP Verify Error:", error);
      alert("Invalid OTP or verification failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <ScreenWrapper>
      <div className="w-full flex items-center mb-6 sm:mb-8">
        <button onClick={onBack} className="p-2 mr-4 text-gray-600 hover:bg-gray-200 rounded-full transition-colors duration-200" aria-label="Go back">
          <svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
          </svg>
        </button>
        <h1 className="text-2xl sm:text-3xl md:text-4xl font-semibold text-gray-800 text-center flex-grow">
          {otpSent ? 'Verify OTP' : 'Login with Mobile'}
        </h1>
      </div>
      
      <div className="flex flex-col items-center flex-grow justify-center w-full space-y-6 max-w-md mx-auto">
        {!otpSent ? (
          <>
            <div className="w-full">
              <label className="block text-sm font-medium text-gray-700 mb-2">Mobile Number</label>
              <div className="relative">
                <span className="absolute left-3 top-3 text-gray-500 font-medium">+91</span>
                <input
                  type="tel"
                  value={phone}
                  onChange={(e) => {
                    const val = e.target.value.replace(/\D/g, '').slice(0, 10);
                    setPhone(val);
                  }}
                  placeholder="Enter 10-digit number"
                  className="w-full pl-12 p-3 rounded-xl border border-gray-300 focus:outline-none focus:ring-2 focus:ring-cyan-400 font-inter text-lg"
                  autoFocus
                />
              </div>
            </div>
            <button
              onClick={handleSendOtp}
              disabled={loading || phone.length < 10}
              className={`w-full py-3 px-6 rounded-xl font-bold text-white shadow-lg transition duration-300 transform hover:scale-[1.02] ${
                loading || phone.length < 10 
                  ? 'bg-gray-400 cursor-not-allowed' 
                  : 'bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-700 hover:to-blue-700'
              }`}
            >
              {loading ? 'Sending...' : 'Get OTP'}
            </button>
          </>
        ) : (
          <>
            <div className="w-full text-center mb-4">
              <p className="text-gray-600">Enter OTP sent to +91 {phone}</p>
              <button onClick={() => setOtpSent(false)} className="text-cyan-600 text-sm hover:underline mt-1">
                Change Number
              </button>
            </div>
            <div className="w-full">
              <input
                type="text"
                value={otp}
                onChange={(e) => {
                   const val = e.target.value.replace(/\D/g, '').slice(0, 6);
                   setOtp(val);
                }}
                placeholder="Enter 6-digit OTP"
                className="w-full p-3 text-center tracking-[0.5em] text-2xl font-bold rounded-xl border border-gray-300 focus:outline-none focus:ring-2 focus:ring-cyan-400 font-inter"
                autoFocus
              />
            </div>
            <button
              onClick={handleVerifyOtp}
              disabled={loading || otp.length < 6}
              className={`w-full py-3 px-6 rounded-xl font-bold text-white shadow-lg transition duration-300 transform hover:scale-[1.02] ${
                loading || otp.length < 6
                  ? 'bg-gray-400 cursor-not-allowed' 
                  : 'bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-700 hover:to-blue-700'
              }`}
            >
              {loading ? 'Verifying...' : 'Verify & Login'}
            </button>
            <p className="text-sm text-gray-500 mt-4">
              Test OTP: <strong>246802</strong>
            </p>
          </>
        )}
      </div>
    </ScreenWrapper>
  );
};
// PolicyComparisonSidePanel Component - Modified for split-screen view
// UploadDocumentScreen Component - New screen for uploading policy documents
const UploadDocumentScreen = ({ onBack, onDocumentUpload }) => {
    const [selectedFile, setSelectedFile] = useState(null);
    const [uploading, setUploading] = useState(false);
    const [uploadMessage, setUploadMessage] = useState('');
    
    const handleFileChange = (event) => {
        if (event.target.files && event.target.files[0]) {
            setSelectedFile(event.target.files[0]);
            setUploadMessage('');
        }
    };
    
    const handleUpload = () => {
        if (!selectedFile) {
            setUploadMessage('Please select a file to upload.');
            return;
        }
        setUploading(true);
        setUploadMessage('Uploading...');
        // Simulate file upload (e.g., to a server)
        setTimeout(() => {
            setUploading(false);
            setUploadMessage(`"${selectedFile.name}" uploaded successfully! Analyzing document...`);
            // In a real app, you would send the file to a backend for processing
            // For now, we simulate success and then call a callback
            setTimeout(() => {
                onDocumentUpload(selectedFile.name); // Callback to parent
            }, 2000);
        }, 3000);
    };
    
    return (
        <ScreenWrapper isCentered={true} maxWidthClass="max-w-xl">
            <h1 className="text-2xl sm:text-3xl md:text-4xl font-semibold text-gray-800 mb-6 text-center">
                Upload Policy Document
            </h1>
            <p className="text-base sm:text-lg text-gray-600 mb-8 text-center">
                Upload your existing policy document (PDF, DOCX) to get a tailored recommendation.
            </p>
            <div className="flex flex-col items-center justify-center p-6 bg-gray-50 border border-gray-200 rounded-xl shadow-inner w-full max-w-md">
                <input
                    type="file"
                    accept=".pdf,.doc,.docx"
                    onChange={handleFileChange}
                    className="block w-full text-sm text-gray-500
                               file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0
                               file:text-sm file:font-semibold
                               file:bg-cyan-600 file:text-white
                               hover:file:bg-cyan-700 mb-4"
                    aria-label="Upload policy document"
                />
                {selectedFile && (
                    <p className="text-gray-700 text-sm mb-4 text-center">Selected file: <span className="font-medium">{selectedFile.name}</span></p>
                )}
                {uploadMessage && (
                    <p className={`text-sm mb-4 ${uploadMessage.includes('successfully') ? 'text-green-600' : 'text-red-600'}`}>
                        {uploadMessage}
                    </p>
                )}
                <button
                    onClick={handleUpload}
                    disabled={!selectedFile || uploading}
                    className={`font-bold py-3 px-8 rounded-xl shadow-lg transition duration-300 ease-in-out transform hover:scale-105 focus:outline-none focus:ring-4
                        ${selectedFile && !uploading ? 'bg-cyan-600 hover:bg-cyan-700 text-white focus:ring-cyan-300' : 'bg-gray-300 text-gray-500 cursor-not-allowed'}`}
                    aria-label="Analyze document"
                >
                    {uploading ? 'Processing...' : 'Analyze Document'}
                </button>
            </div>
            <button
                onClick={onBack}
                className="mt-8 px-4 py-2 text-gray-600 border border-gray-300 rounded-lg hover:bg-gray-100 transition-colors duration-200 text-sm font-medium"
                aria-label="Back to plans"
            >
                Back to Plans
            </button>
        </ScreenWrapper>
    );
};
// PolicyDetailScreen Component - Displays specific details about a selected policy
const PolicyDetailScreen = ({ policy, onBack, onTalkToAdvisor, comparisonFeedback, policiesToCompareCount }) => {
  // Move the useEffect outside of the conditional return
  useEffect(() => {
    // Scroll to the top when this component mounts (i.e., new screen navigation)
    window.scrollTo(0, 0);
  }, []);
  
  if (!policy) {
    return (
        <div className="flex flex-col h-full bg-gray-50 w-full max-w-3xl mx-auto rounded-xl shadow-lg border border-gray-200">
            <div className="flex-grow p-6 overflow-y-auto">
                <h1 className="text-3xl sm:text-4xl font-semibold text-gray-800 mb-6 text-center">Policy Not Found</h1>
                <p className="text-center text-gray-600">The policy you are looking for does not exist.</p>
            </div>
        </div>
    );
  }
  
  return (
    <div className="flex flex-col h-full bg-gray-50 w-full max-w-4xl mx-auto rounded-xl shadow-lg border border-gray-200 overflow-y-auto">
      <div className="flex-grow p-6 sm:p-8">
        <h1 className="text-2xl sm:text-3xl md:text-4xl font-semibold text-gray-800 mb-6 text-center">Policy Details</h1>
        <h2 className="text-xl sm:text-2xl font-bold text-gray-700 mb-4 text-center">{policy.name} ({policy.company})</h2>
        <p className="text-gray-600 text-center mb-6 italic">{policy.shortDescription}</p>
        
        {/* Policy rating information */}
        <div className="flex flex-col sm:flex-row justify-center items-center gap-4 sm:gap-8 mb-8">
          <div className="flex flex-col items-center bg-white p-4 rounded-xl shadow-md border border-gray-200">
            <span className="text-sm text-gray-600 mb-1">Rating</span>
            <div className="flex items-center">
              <span className="text-xl font-bold text-yellow-500 mr-1">{'★'.repeat(Math.floor(policy.rating))}</span>
              {policy.rating % 1 !== 0 && <span className="text-xl font-bold text-yellow-500">★</span>}
              <span className="text-lg font-semibold text-gray-700 ml-1">{policy.rating}</span>
            </div>
            <span className="text-xs text-gray-500 mt-1">({policy.reviewsCount} reviews)</span>
          </div>
        </div>
        
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
          <div className="bg-white p-5 rounded-xl shadow-md border border-gray-200">
            <h3 className="text-lg sm:text-xl font-semibold text-gray-800 mb-3 flex items-center">
                <svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6 text-cyan-500 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>
                Must Have Features
            </h3>
            <ul className="list-disc list-inside text-gray-600 space-y-2 ml-4">
              {policy.mustHave.map((benefit, index) => (
                <li key={index}>{benefit}</li>
              ))}
            </ul>
          </div>
          <div className="bg-white p-5 rounded-xl shadow-md border border-gray-200">
            <h3 className="text-lg sm:text-xl font-semibold text-gray-800 mb-3 flex items-center">
                <svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6 text-red-500 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2m7-2a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>
                Good To Have Features
            </h3>
            <ul className="list-disc list-inside text-gray-600 space-y-2 ml-4">
              {policy.goodToHave.map((exclusion, index) => (
                <li key={index}>{exclusion}</li>
              ))}
            </ul>
          </div>
        </div>
        <div className="bg-white p-5 rounded-xl shadow-md border border-gray-200 mb-8">
          <h3 className="text-lg sm:text-xl font-semibold text-gray-800 mb-3 flex items-center">
            <svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6 text-purple-500 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" /></svg>
            Add On
          </h3>
            <ul className="list-disc list-inside text-gray-600 space-y-2 ml-4">
              {policy.addOns.map((criterion, index) => (
                <li key={index}>{criterion}</li>
              ))}
            </ul>
          </div>
        
        {/* Additional policy information section */}
        <div className="bg-white p-5 rounded-xl shadow-md border border-gray-200 mb-8">
          <h3 className="text-lg sm:text-xl font-semibold text-gray-800 mb-3 flex items-center">
            <svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6 text-green-500 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>
            Why Choose This Policy
          </h3>
          <p className="text-gray-600">
            This {policy.type.toLowerCase()} insurance policy from {policy.company} offers comprehensive coverage with excellent customer satisfaction. 
            With a rating of {policy.rating} out of 5 from {policy.reviewsCount.toLocaleString()} reviews, it's a trusted choice among customers looking for reliable protection.
          </p>
        </div>
        
        {comparisonFeedback && (
            <p className="text-center text-sm mt-4 p-2 bg-yellow-100 text-yellow-800 rounded-md">
                {comparisonFeedback}
            </p>
        )}
        {/* Call to Action Buttons */}
        <div className="text-center mt-8 space-y-4 flex flex-col sm:flex-row justify-center sm:space-y-0 sm:space-x-4">
            {/* Removed Back to List button */}
            {/* Removed Compare button */}
            <button
                onClick={() => onTalkToAdvisor(policy)}
                className="bg-cyan-600 hover:bg-cyan-700 text-white font-bold py-3 px-6 rounded-xl shadow-lg transition duration-300 ease-in-out transform hover:scale-105 focus:outline-none focus:ring-4 focus:ring-cyan-300"
                aria-label="Get unbiased advice"
            >
                Get Unbiased Advice
            </button>
        </div>
      </div>
    </div>
  );
};
// PaymentScreen Component - New screen for payment processing
const PaymentScreen = ({ 
  policiesToCompare, 
  onBack, 
  onPaymentSuccess, 
  onCancel 
}) => {
  const { user, updateUser } = useAuth();
  const [isProcessing, setIsProcessing] = useState(false);
  
  // Use flat premium pricing
  const pricingInfo = PAYMENT_PRICING.premium;
  
  const handlePaymentSubmit = async (e) => {
    e.preventDefault();
    setIsProcessing(true);
    
    try {
      // Step 1: Create order on backend
      const orderResponse = await apiRequestJSON('/api/payment/create-order', withJsonBody({
          amount: pricingInfo.price * 100, // Amount in paise
          currency: 'INR',
          user_id: user?.user?.id
      }));
      
      if (!orderResponse || !orderResponse.id) {
          throw new Error('Failed to create order');
      }
      
      // Step 2: Initialize Razorpay
      const options = {
          key: orderResponse.key, // Get key from backend response
          amount: orderResponse.amount,
          currency: orderResponse.currency,
          name: 'Polysee Insurance',
          description: pricingInfo.description,
          order_id: orderResponse.id,
          handler: async function (response) {
              // Step 3: Verify payment on backend
              try {
                  const verifyResponse = await apiRequestJSON('/api/payment/verify', withJsonBody({
                      razorpay_order_id: response.razorpay_order_id,
                      razorpay_payment_id: response.razorpay_payment_id,
                      razorpay_signature: response.razorpay_signature,
                      user_id: user?.user?.id
                  }));
                  
                  if (verifyResponse.status === 'success') {
                      // Update context with user data from backend
                      if (user && user.user) {
                          updateUser({
                              ...user,
                              user: {
                                  ...user.user,
                                  ...(verifyResponse.user || {}),
                                  is_premium: true,
                              },
                              is_premium: true
                          });
                      }
                      onPaymentSuccess();
                  } else {
                      alert(verifyResponse.message || "Payment verification failed");
                  }
              } catch (error) {
                  console.error("Verification error:", error);
                  alert("Payment verification failed. Please contact support.");
              }
          },
          prefill: {
              name: user?.user?.name,
              email: user?.user?.email,
              contact: user?.user?.phone
          },
          theme: {
              color: "#0891b2"
          },
          modal: {
              ondismiss: function() {
                  setIsProcessing(false);
              }
          }
      };
      
      const razorpay = new window.Razorpay(options);
      razorpay.open();
      
    } catch (error) {
        console.error("Payment error:", error);
        alert("Payment failed. Please try again.");
        setIsProcessing(false);
    }
  };
  
  return (
    <div className="flex flex-col h-full bg-gray-50 w-full max-w-4xl mx-auto rounded-xl shadow-lg border border-gray-200 overflow-y-auto">
      <div className="p-4 sm:p-6 border-b border-gray-200 flex items-center">
        <button 
          onClick={onBack}
          className="p-2 mr-4 text-gray-600 hover:bg-gray-200 rounded-full transition-colors duration-200"
          aria-label="Go back"
        >
          <svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
          </svg>
        </button>
        <h1 className="text-2xl sm:text-3xl font-semibold text-gray-800">Payment</h1>
      </div>
      
      <div className="flex-grow p-4 sm:p-6">
        <div className="bg-white rounded-xl shadow-md p-6">
          <h2 className="text-xl font-semibold text-gray-800 mb-6">Order Summary</h2>
          
          <div className="space-y-4 mb-6">
            <div className="flex justify-between items-center pt-4 border-t border-gray-200">
              <span className="text-gray-600">Plan:</span>
              <span className="font-medium">{pricingInfo.description}</span>
            </div>
            
            <div className="flex justify-between items-center pb-4 border-b border-gray-200">
              <span className="text-lg font-semibold">Total Amount:</span>
              <span className="text-2xl font-bold text-cyan-600">₹{pricingInfo.price}</span>
            </div>
          </div>
          
          <div className="bg-cyan-50 rounded-lg p-4 mb-6">
            <h3 className="font-semibold text-cyan-800 mb-3">What's Included:</h3>
            <ul className="text-sm text-cyan-700 space-y-2">
              <li className="flex items-start">
                <svg className="w-5 h-5 mr-2 mt-0.5 text-cyan-600 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                </svg>
                30 days of unlimited policy comparisons
              </li>
              <li className="flex items-start">
                <svg className="w-5 h-5 mr-2 mt-0.5 text-cyan-600 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                </svg>
                AI-powered policy recommendations
              </li>
              <li className="flex items-start">
                <svg className="w-5 h-5 mr-2 mt-0.5 text-cyan-600 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                </svg>
                Expert policy advisor chat support
              </li>
              <li className="flex items-start">
                <svg className="w-5 h-5 mr-2 mt-0.5 text-cyan-600 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                </svg>
                Detailed feature analysis & insights
              </li>
              <li className="flex items-start">
                <svg className="w-5 h-5 mr-2 mt-0.5 text-cyan-600 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                </svg>
                Save and track your policy selections
              </li>
            </ul>
          </div>
          
          <div className="flex flex-wrap gap-2 mb-6">
            <div className="px-3 py-1.5 bg-green-100 text-green-800 rounded-full text-xs font-medium flex items-center">
              <svg className="w-3 h-3 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
              </svg>
              Secure Payment
            </div>
            <div className="px-3 py-1.5 bg-blue-100 text-blue-800 rounded-full text-xs font-medium flex items-center">
              <svg className="w-3 h-3 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
              </svg>
              Instant Access
            </div>
            <div className="px-3 py-1.5 bg-purple-100 text-purple-800 rounded-full text-xs font-medium flex items-center">
              <svg className="w-3 h-3 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              Money Back Guarantee
            </div>
          </div>

          <form onSubmit={handlePaymentSubmit}>
            <div className="flex flex-col sm:flex-row gap-3">
              <button
                type="submit"
                disabled={isProcessing}
                className={`flex-1 py-4 px-6 rounded-lg font-semibold text-lg transition-all duration-200 ${
                  isProcessing
                    ? 'bg-gray-400 text-white cursor-not-allowed'
                    : 'bg-cyan-600 text-white hover:bg-cyan-700 hover:shadow-lg transform hover:-translate-y-0.5'
                }`}
              >
                {isProcessing ? (
                  <span className="flex items-center justify-center">
                    <svg className="animate-spin -ml-1 mr-3 h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                    </svg>
                    Processing...
                  </span>
                ) : (
                  `Pay ₹${pricingInfo.price}`
                )}
              </button>
              <button
                type="button"
                onClick={onCancel}
                disabled={isProcessing}
                className="sm:w-32 py-4 px-6 rounded-lg font-semibold border-2 border-gray-300 text-gray-700 hover:bg-gray-50 transition-colors duration-200 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Cancel
              </button>
            </div>
          </form>
          
          <p className="text-xs text-gray-500 text-center mt-4">
            Payment is processed securely through Razorpay. You'll be redirected to complete the payment.
          </p>
        </div>
      </div>
    </div>
  );
};

const App = () => {
  const { user, updateUser, isSubscribed, questionCount } = useAuth(); // Add useAuth hook with subscription status
  // ============================================================================
  // API Data State
  // ============================================================================
  const [policiesData, setPoliciesData] = useState(fallbackPoliciesData); // Start with fallback
  const [isLoadingPolicies, setIsLoadingPolicies] = useState(true);
  const [apiError, setApiError] = useState(null);
  
  // ============================================================================
  // Screen Navigation State
  // ============================================================================
  // Persist screen state in localStorage (only for certain screens)
  const getInitialScreen = () => {
    if (typeof window !== 'undefined') {
      // Check URL hash for direct page access (e.g. #prompt-editor)
      const hash = window.location.hash.replace('#', '');
      if (hash === 'prompt-editor') {
        return 'promptEditor';
      }
      const savedScreen = localStorage.getItem('currentScreen');
      // Only restore chat-related screens, not auth screens
      if (savedScreen && ['policyAdvisorChat', 'policyListing'].includes(savedScreen)) {
        return savedScreen;
      }
    }
    return 'home';
  };
  const [currentScreen, setCurrentScreen] = useState(getInitialScreen);
  const [navigationHistory, setNavigationHistory] = useState(['home']); // Track navigation history for better back button behavior
  const [selectedPolicyType, setSelectedPolicyType] = useState(null);
  const [selectedPolicyId, setSelectedPolicyId] = useState(null);
  const [uploadedPolicyFileName, setUploadedPolicyFileName] = useState(null);
  const [policiesToCompare, setPoliciesToCompare] = useState([]); // State to hold policies for comparison (can be 1, 2, or 0)
  const [comparisonFeedback, setComparisonFeedback] = useState(''); // Feedback for comparison selection
  const [showMenuSidePanel, setShowMenuSidePanel] = useState(false); // New state for menu side panel
  const [initialPolicyForChat, setInitialPolicyForChat] = useState(null); // State for initial policy in chat
  const [isDirectChatAccess, setIsDirectChatAccess] = useState(false); // New state to track if chat was accessed directly
  const [policyForAdvice, setPolicyForAdvice] = useState(null); // New state to track policy selected for advice
  const [showSingleComparison, setShowSingleComparison] = useState(false); // New state for single policy comparison
  const [expandedFeatureCategory, setExpandedFeatureCategory] = useState(null); // New state for expanded feature category
  const [showChatPolicyFeaturesDropdown, setShowChatPolicyFeaturesDropdown] = useState(false); // New state for chat policy features dropdown
  const [showComparisonSidePanel, setShowComparisonSidePanel] = useState(false); // New state for comparison side panel visibility
  const [showProfileModal, setShowProfileModal] = useState(false); // New state for user profile modal
  const [showSubscriptionModal, setShowSubscriptionModal] = useState(false); // New state for subscription modal
  
  // NEW: State for floating policy button
  const [floatingPolicy, setFloatingPolicy] = useState(null);
  
  // NEW: State for payment modal
  const [showPaymentModal, setShowPaymentModal] = useState(false);
  
  // NEW: State for compare payment modal
  const [showComparePaymentModal, setShowComparePaymentModal] = useState(false);
  
  // NEW: State to track if user has seen compare payment modal
  const [hasSeenComparePaymentModal, setHasSeenComparePaymentModal] = useState(false);
  
  // NEW: State for chat history sidebar
  const [showChatHistorySidebar, setShowChatHistorySidebar] = useState(true);
  
  // NEW: State for user subscription status
  const [userSubscription, setUserSubscription] = useState('Free');
  
  // NEW: State to track last compared policies for feature-specific comparison
  const [lastComparedPolicies, setLastComparedPolicies] = useState(null);

  // NEW: State for feedback modal
  const [showFeedbackModal, setShowFeedbackModal] = useState(false);
  const feedbackShownForChats = useRef(new Set());
  const [feedbackToast, setFeedbackToast] = useState(false);

  // State for pre-filling chat input without auto-sending
  const [prefillMessage, setPrefillMessage] = useState('');
  
  // ============================================================================
  // Fetch Policies from Backend on Mount
  // ============================================================================
  useEffect(() => {
    const loadPolicies = async () => {
      setIsLoadingPolicies(true);
      setApiError(null);
      try {
        const policies = await fetchPoliciesFromAPI();
        console.log('📦 Received policies from API:', policies);
        console.log('📊 Policies count:', policies ? policies.length : 0);
        if (policies && policies.length > 0) {
          // Transform policies to include features in the UI format
          const transformedPolicies = policies.map(policy => {
            const mustHave = [];
            const goodToHave = [];
            const addOns = [];

            // Map Must Have features
            if (policy.claim_settlement_ratio) {
              // Format CSR to 1 decimal place
              const csrVal = policy.claim_settlement_ratio.toString().replace('%', '').trim();
              const csrNum = parseFloat(csrVal);
              const csrFormatted = !isNaN(csrNum) ? `${csrNum.toFixed(1)}%` : policy.claim_settlement_ratio;
              mustHave.push(`Claim Settlement Ratio: ${csrFormatted}`);
            }
            if (policy.hospital_network) {
              // Remove trailing "hospitals" word from the value
              const hospitalVal = policy.hospital_network.replace(/\s*hospitals?\s*$/i, '').trim();
              mustHave.push(`Hospital Network: ${hospitalVal}`);
            }
            if (policy.room_rent) mustHave.push(`Room Rent: ${policy.room_rent}`);
            if (policy.copayment) mustHave.push(`Copayment: ${policy.copayment}`);
            if (policy.restoration_benefit) mustHave.push(`Restoration Benefit: ${policy.restoration_benefit}`);
            if (policy.pre_post_hospitalization_coverage) mustHave.push(`Pre & Post Hospitalization: ${policy.pre_post_hospitalization_coverage}`);

            // Map Good to Have features
            if (policy.waiting_period) goodToHave.push(`Waiting Period: ${policy.waiting_period}`);
            if (policy.no_claim_bonus) goodToHave.push(`No Claim Bonus: ${policy.no_claim_bonus}`);
            if (policy.disease_sub_limits) goodToHave.push(`Disease Sub-limits: ${policy.disease_sub_limits}`);
            if (policy.alternate_treatment_coverage) goodToHave.push(`AYUSH Treatment: ${policy.alternate_treatment_coverage}`);
            if (policy.maternity_care) goodToHave.push(`Maternity Care: ${policy.maternity_care}`);
            if (policy.newborn_care) goodToHave.push(`Newborn Care: ${policy.newborn_care}`);
            if (policy.health_checkups) goodToHave.push(`Health Checkups: ${policy.health_checkups}`);

            // Map Add-ons
            if (policy.domiciliary) addOns.push(`Domiciliary: ${policy.domiciliary}`);
            if (policy.outpatient_department) addOns.push(`OPD Coverage: ${policy.outpatient_department}`);
            if (policy.lifelong_renewal) addOns.push(`Lifelong Renewal: ${policy.lifelong_renewal}`);
            if (policy.critical_illness_rider) addOns.push(`Critical Illness Rider: ${policy.critical_illness_rider}`);
            if (policy.accident_disability_rider) addOns.push(`Accident & Disability Rider: ${policy.accident_disability_rider}`);

            return {
              ...policy,
              // Keep existing name and company from API (already correct)
              // name: policy.name (already exists)
              // company: policy.company (already exists)
              // shortDescription: policy.shortDescription (already exists)
              // priceRange: policy.priceRange (already exists)
              // Features - keep existing or add new ones
              mustHave: mustHave.length > 0 ? mustHave : (policy.benefits || []),
              goodToHave: goodToHave.length > 0 ? goodToHave : (policy.exclusions || []),
              addOns: addOns.length > 0 ? addOns : (policy.eligibility || [])
            };
          });

          setPoliciesData(transformedPolicies);
          console.log(`✅ Loaded ${transformedPolicies.length} policies from backend`);
        } else {
          console.log('⚠️ No policies from API, using fallback data');
        }
      } catch (error) {
        console.error('Failed to load policies:', error);
        setApiError('Failed to connect to backend. Using sample data.');
      } finally {
        setIsLoadingPolicies(false);
      }
    };
    loadPolicies();

    // Event listeners for modals and navigation
    const handleOpenPaymentModal = () => setShowSubscriptionModal(true); // Open subscription modal
    const handleOpenProfileModal = () => setShowProfileModal(true);
    const handleNavigateToPromptEditor = () => setCurrentScreen('promptEditor');

    window.addEventListener('openPaymentModal', handleOpenPaymentModal);
    window.addEventListener('openProfileModal', handleOpenProfileModal);
    window.addEventListener('navigateToPromptEditor', handleNavigateToPromptEditor);

    return () => {
      window.removeEventListener('openPaymentModal', handleOpenPaymentModal);
      window.removeEventListener('openProfileModal', handleOpenProfileModal);
      window.removeEventListener('navigateToPromptEditor', handleNavigateToPromptEditor);
    };
  }, []); // Run once on mount
  
  const initialChatId = 'chat-initial-' + Date.now();
  
  // Generate initial bot message based on whether a policy type is already selected
  const getInitialBotMessageText = (policyType, policiesForChat = [], uploadedDocName = null) => {
    if (policiesForChat.length >= 3 && uploadedDocName) {
      const policyNames = policiesForChat.map(p => `"${p.name}"`).join(', ');
      return `Hello! I see you're comparing ${policyNames}, and your uploaded document "${uploadedDocName}". What would you like to know about these policies? Compare`;
    } else if (policiesForChat.length >= 3) {
      const policyNames = policiesForChat.map(p => `"${p.name}"`).join(', ');
      return `Hello! I see you're comparing ${policyNames}. What would you like to know about these policies? Compare`;
    } else if (policiesForChat.length === 2 && uploadedDocName) {
      const [policy1, policy2] = policiesForChat;
      return `Hello! I see you're comparing "${policy1.name}", "${policy2.name}", and your uploaded document "${uploadedDocName}". What would you like to know about these policies? Compare`;
    } else if (policiesForChat.length === 2) {
      const [policy1, policy2] = policiesForChat;
      return `Hello! I see you're comparing "${policy1.name}" and "${policy2.name}". What would you like to know about these two policies? Compare`;
    } else if (policiesForChat.length === 1 && uploadedDocName) {
      const policy = policiesForChat[0];
      return `Hello! I see you're comparing "${policy.name}" and your uploaded document "${uploadedDocName}". What would you like to know about these two? Compare`;
    } else if (policiesForChat.length === 1) {
      const policy = policiesForChat[0];
      return `Hello! I'm your Policy Advisor. You're viewing "${policy.name}". What would you like to know about this policy?`;
    }
    return policyType
      ? `Hello! I'm your Policy Advisor. I can help you with ${policyType.toLowerCase()} insurance decisions. What would you like to know about ${policyType} policies?`
      : `Hello! I'm your Policy Advisor. I can help you with insurance decisions. What types of policies are you interested in?`;
  }
  
  const generateMessageId = () => `msg-${Date.now()}-${Math.random().toString(16).slice(2)}`;

  const clonePolicies = (policies = []) => policies.map(policy => ({ ...policy }));

  const determineSelectionType = (policies = [], uploadedDocName = null) => {
    const policiesCount = Array.isArray(policies) ? policies.length : 0;
    const totalItems = policiesCount + (uploadedDocName ? 1 : 0);

    if (totalItems >= 2) {
      return 'COMPARISON';
    }

    if (policiesCount === 1) {
      return 'SINGLE_POLICY';
    }

    return 'GENERAL';
  };

  const createChatContext = (policiesForChat = [], uploadedDocName = null, initialPolicyId = null, overrides = {}) => {
    const clonedPolicies = clonePolicies(policiesForChat);
    return {
      selectionType: determineSelectionType(clonedPolicies, uploadedDocName),
      policies: clonedPolicies,
      uploadedDocName: uploadedDocName || null,
      initialPolicyId: initialPolicyId || (clonedPolicies[0]?.id ?? null),
      initialQuestion: overrides.initialQuestion ?? null,
      policyForAdviceId: overrides.policyForAdviceId ?? (initialPolicyId || (clonedPolicies[0]?.id ?? null)),
    };
  };

  const snapshotCurrentChatContext = () => {
    return createChatContext(
      policiesToCompare,
      uploadedPolicyFileName,
      initialPolicyForChat ? initialPolicyForChat.id : null,
      {
        initialQuestion: null,
        policyForAdviceId: policyForAdvice ? policyForAdvice.id : null,
      }
    );
  };

  const buildTitleFromContext = (context, fallbackTitle = 'General Inquiry') => {
    if (!context) {
      return fallbackTitle;
    }

    const { selectionType, policies = [], uploadedDocName, initialQuestion } = context;

    if (selectionType === 'SINGLE_POLICY' && policies.length > 0) {
      return policies[0].name || fallbackTitle;
    }

    if (selectionType === 'COMPARISON') {
      if (policies.length >= 2) {
        const [firstPolicy, secondPolicy] = policies;
        const totalItems = policies.length + (uploadedDocName ? 1 : 0);
        const baseTitle = `${firstPolicy.name} vs ${secondPolicy.name}`;
        const remaining = totalItems - 2;
        return remaining > 0 ? `${baseTitle} +${remaining}` : baseTitle;
      }

      if (policies.length === 1 && uploadedDocName) {
        return `${policies[0].name} vs ${uploadedDocName}`;
      }
    }

    if (selectionType === 'GENERAL' && initialQuestion) {
      return initialQuestion.length > 30 ? `${initialQuestion.slice(0, 30)}...` : initialQuestion;
    }

    return fallbackTitle;
  };

  // Helper function to find existing thread by policy context
  const findExistingThreadByContext = (targetContext, histories) => {
    if (!targetContext || !histories || histories.length === 0) {
      return null;
    }

    const { selectionType, policies = [] } = targetContext;

    // For GENERAL chats, find existing general thread
    if (selectionType === 'GENERAL') {
      return histories.find(chat => chat.context?.selectionType === 'GENERAL') || null;
    }

    // For SINGLE_POLICY, find thread with same policy
    if (selectionType === 'SINGLE_POLICY' && policies.length > 0) {
      const targetPolicyId = policies[0]?.id;
      return histories.find(chat => {
        if (chat.context?.selectionType !== 'SINGLE_POLICY') return false;
        const chatPolicies = chat.context?.policies || [];
        return chatPolicies.length > 0 && chatPolicies[0]?.id === targetPolicyId;
      }) || null;
    }

    // For COMPARISON, find thread with same set of policies (order doesn't matter)
    if (selectionType === 'COMPARISON' && policies.length >= 2) {
      const targetPolicyIds = policies.map(p => p.id).sort();
      return histories.find(chat => {
        if (chat.context?.selectionType !== 'COMPARISON') return false;
        const chatPolicies = chat.context?.policies || [];
        if (chatPolicies.length !== policies.length) return false;
        const chatPolicyIds = chatPolicies.map(p => p.id).sort();
        return targetPolicyIds.every((id, idx) => id === chatPolicyIds[idx]);
      }) || null;
    }

    return null;
  };

  const applyChatContext = (context) => {
    if (!context) {
      setPoliciesToCompare([]);
      setComparisonFeedback('');
      setInitialPolicyForChat(null);
      setUploadedPolicyFileName(null);
      setShowSingleComparison(false);
      setFloatingPolicy(null);
      setLastComparedPolicies(null);
      setShowComparisonSidePanel(false);
      setPolicyForAdvice(null);
      return;
    }

    const policiesClone = clonePolicies(context.policies || []);
    const totalItems = policiesClone.length + (context.uploadedDocName ? 1 : 0);
  const advicePolicy = context.policyForAdviceId
    ? policiesClone.find((policy) => policy.id === context.policyForAdviceId)
    : null;

    setPoliciesToCompare(policiesClone);
    setUploadedPolicyFileName(context.uploadedDocName || null);

    if (context.selectionType === 'SINGLE_POLICY') {
    const primaryPolicy = advicePolicy || policiesClone[0] || null;
      setInitialPolicyForChat(primaryPolicy);
      setComparisonFeedback(primaryPolicy ? '1 policy selected.' : '');
      setShowSingleComparison(true);
      setFloatingPolicy(primaryPolicy);
      setLastComparedPolicies(null);
      setShowComparisonSidePanel(false);
      setPolicyForAdvice(primaryPolicy);
    } else if (context.selectionType === 'COMPARISON') {
      setInitialPolicyForChat(null);
      setShowSingleComparison(policiesClone.length === 1 && !!context.uploadedDocName);
      if (totalItems > 0) {
        const label = totalItems === 1 ? 'item' : 'items';
        setComparisonFeedback(`${totalItems} ${label} selected.`);
      } else {
        setComparisonFeedback('');
      }
      setFloatingPolicy(null);

      if (policiesClone.length >= 2) {
        setLastComparedPolicies(policiesClone.map((policy) => ({ id: policy.id, name: policy.name })));
        // Don't auto-open comparison panel - let user click "View Comparison Table" button
        // setShowComparisonSidePanel(true);
      } else {
        setLastComparedPolicies(null);
        setShowComparisonSidePanel(false);
      }

      setPolicyForAdvice(null);
    } else {
      setInitialPolicyForChat(null);
      setComparisonFeedback('');
      setShowSingleComparison(false);
      setFloatingPolicy(null);
      setLastComparedPolicies(null);
      setShowComparisonSidePanel(false);
      setPolicyForAdvice(null);
    }
  };

  const [chatHistories, setChatHistories] = useState([
    {
      id: initialChatId,
      title: 'General Chat',
      messages: [
        { id: generateMessageId(), text: getInitialBotMessageText(null), sender: 'bot' }
      ],
      context: createChatContext()
    }
  ]);
  // Try to restore saved chat ID from localStorage
  const getSavedChatId = () => {
    if (typeof window !== 'undefined') {
      return localStorage.getItem('currentChatId');
    }
    return null;
  };
  const savedChatIdRef = React.useRef(getSavedChatId());
  const [currentChatId, setCurrentChatId] = useState(initialChatId);
  const [isChatSidebarOpen, setIsChatSidebarOpen] = useState(false); // Default to closed
  
  // Effect to update the initial message if selectedPolicyType changes
  useEffect(() => {
    // Only update if we are on the initial chat and it has only one bot message
    if (currentChatId === initialChatId && chatHistories.find(chat => chat.id === initialChatId)?.messages.length === 1 && chatHistories.find(chat => chat.id === initialChatId)?.messages[0].sender === 'bot') {
      const updatedInitialBotMessageText = selectedPolicyType
        ? `Hello! I'm your Policy Advisor. I can help you with ${selectedPolicyType.toLowerCase()} insurance decisions. What would you like to know about ${selectedPolicyType} policies?`
        : `Hello! I'm your Policy Advisor. I can help you with insurance decisions. What types of policies are you interested in?`;
      setChatHistories(prevHistories => prevHistories.map(chat =>
        chat.id === initialChatId
          ? { ...chat, messages: [{ id: generateMessageId(), text: updatedInitialBotMessageText, sender: 'bot' }] }
          : chat
      ));
    }
  }, [selectedPolicyType, currentChatId, initialChatId, chatHistories]); // Added dependencies
  
  // NEW: Handle profile update
  const handleUpdateProfile = async (data) => {
    try {
      const response = await apiRequestJSON('/api/user/profile', withJsonBody({
        user_id: user?.user?.id,
        ...data
      }));
      if (response.status === 'success') {
        updateUser({ ...user, user: response.user });
      }
    } catch (error) {
      console.error("Failed to update profile:", error);
      alert("Failed to update profile. Please try again.");
    }
  };

  // NEW: Save chat to backend
  const saveChatToBackend = async (chat) => {
    if (!user?.user?.id) return;
    // Don't persist empty initial chats to the backend
    if (chat.id && chat.id.startsWith('chat-initial-')) return;
    try {
        await apiRequestJSON('/api/user/chats', withJsonBody({
            user_id: user.user.id,
            session_id: chat.id,
            title: chat.title,
            messages: chat.messages,
            context: chat.context
        }));
    } catch (err) {
        console.error("Failed to save chat", err);
    }
  };

  // NEW: Fetch user chats on login and restore saved chat
  useEffect(() => {
    if (user?.user?.id) {
      // Fetch user chats
      apiRequestJSON(`/api/user/chats/${user.user.id}`)
        .then(data => {
          if (data.status === 'success' && data.sessions.length > 0) {
            // Map sessions to chatHistories format
            const sessions = data.sessions.map(s => ({
                id: s.id,
                title: s.title || 'New Chat',
                messages: s.messages,
                context: s.context || {},
                timestamp: new Date(s.updated_at)
            }));

            setChatHistories(prev => {
                // Filter out any sessions that might conflict with current temporary IDs if any
                const newSessions = sessions.filter(s => !prev.find(p => p.id === s.id));
                return [...newSessions, ...prev];
            });

            // Restore saved chat if it exists in loaded sessions
            const savedChatId = savedChatIdRef.current;
            if (savedChatId) {
              const savedChat = sessions.find(s => s.id === savedChatId);
              if (savedChat) {
                setCurrentChatId(savedChatId);
                applyChatContext(savedChat.context);
              }
              // Clear the ref so we don't restore again
              savedChatIdRef.current = null;
            }
          }
        })
        .catch(err => console.error("Failed to fetch chats", err));
    }
  }, [user?.user?.id]);

  // Chat-related functions
  const handleNewChat = (policiesForChat = [], uploadedDocName = null, options = {}) => {
    const {
      skipInitialMessage = false,
      initialPolicyId = null,
      customInitialQuestion = null,
      policyForAdviceId = null,
      policyTypeOverride = undefined,
    } = options;

    const previousContextSnapshot = snapshotCurrentChatContext();
    const defaultPolicyId = policiesForChat[0]?.id ?? null;
    const effectiveInitialPolicyId = initialPolicyId !== null && initialPolicyId !== undefined
      ? initialPolicyId
      : defaultPolicyId;

    const newContext = createChatContext(
      policiesForChat,
      uploadedDocName,
      effectiveInitialPolicyId,
      {
        initialQuestion: customInitialQuestion,
        policyForAdviceId: policyForAdviceId || effectiveInitialPolicyId,
      }
    );

    // Check if there's an existing thread for this policy context
    // This ensures all questions about the same policy/comparison go to the same thread
    const existingThread = findExistingThreadByContext(newContext, chatHistories);

    if (existingThread) {
      // Switch to existing thread instead of creating new one
      setCurrentChatId(existingThread.id);
      applyChatContext(existingThread.context);
      return existingThread;
    }

    // Create new chat session (no existing thread found for this context)
    const newChatId = `chat-${Date.now()}`;
    const shouldIncludeInitialBotMessage = !skipInitialMessage;
    const effectivePolicyType = policyTypeOverride !== undefined ? policyTypeOverride : selectedPolicyType;
    const initialBotMessageText = getInitialBotMessageText(effectivePolicyType, policiesForChat, uploadedDocName);
    // Only include initial message if we have text (getInitialBotMessageText returns null for comparison mode)
    const initialMessages = (shouldIncludeInitialBotMessage && initialBotMessageText)
      ? [
          {
            id: generateMessageId(),
            text: initialBotMessageText,
            sender: 'bot'
          }
        ]
      : [];

    const newChatTitle = newContext.selectionType === 'GENERAL'
      ? 'General Chat'
      : buildTitleFromContext(newContext, 'New Chat');

    const newChatSession = {
      id: newChatId,
      title: newChatTitle,
      messages: initialMessages,
      context: newContext
    };

    setChatHistories((prev) => {
      const updatedHistories = prev.map((chat) => {
        if (chat.id !== currentChatId) {
          return chat;
        }

        const firstUserMessage = chat.messages.find((msg) => msg.sender === 'user');
        const mergedContext = {
          ...previousContextSnapshot,
          initialQuestion:
            chat.context?.initialQuestion ||
            previousContextSnapshot.initialQuestion ||
            (firstUserMessage ? firstUserMessage.text : null),
        };

        let updatedTitle = chat.title;
        if (updatedTitle === 'New Chat' || updatedTitle === 'General Chat') {
          const fallbackTitle = firstUserMessage
            ? (firstUserMessage.text.length > 30 ? `${firstUserMessage.text.slice(0, 30)}...` : firstUserMessage.text)
            : 'General Chat';
          updatedTitle = buildTitleFromContext(mergedContext, fallbackTitle);
        }

        return {
          ...chat,
          context: mergedContext,
          title: updatedTitle
        };
      });

      return [...updatedHistories, newChatSession];
    });

    setCurrentChatId(newChatId);
    applyChatContext(newContext);
    setShowChatHistorySidebar(false);

    return newChatSession;
  };
  const handleNewMessage = async (message, sender, options = {}) => {
    const {
      chatId: explicitChatId = null,
      chatContextOverride = null,
      chatSnapshot = null,
    } = options;

    const targetChatId = explicitChatId || currentChatId;
    if (!targetChatId) {
      console.warn('No active chat available to append message.');
      return;
    }

    // Check if free user has exceeded question limit
    if (sender === 'user' && !isSubscribed && questionCount >= 10) {
      // Show subscription modal for free users who exceeded question limit
      setShowSubscriptionModal(true);
      return;
    }

    // Check if this is a feature-specific query after a comparison
    let enhancedMessage = message;
    let autoSelectedPolicyIds = [];
    
    if (sender === 'user') {
      const lowerMessage = message.toLowerCase();
      
      // List of common insurance features to detect
      const featureKeywords = [
        'copayment', 'co-payment', 'co payment',
        'room rent', 'room limit',
        'maternity', 'maternity care', 'maternity coverage',
        'pre-post hospitalization', 'pre and post', 'pre & post',
        'claim settlement', 'csr',
        'network hospital', 'hospital network',
        'waiting period',
        'no claim bonus', 'ncb',
        'restoration', 'sum insured restoration',
        'ayush', 'ayush treatment', 'alternative treatment',
        'daycare', 'day care',
        'ambulance',
        'health checkup',
        'opd', 'outpatient',
        'critical illness',
        'domiciliary',
        'newborn', 'new born'
      ];
      
      // Check if user is explicitly asking for general information
      const wantsGeneralInfo = lowerMessage.includes('in general') || 
                               lowerMessage.includes('generally') ||
                               lowerMessage.includes('what is') ||
                               lowerMessage.includes('what are') ||
                               lowerMessage.includes('explain') ||
                               lowerMessage.includes('definition');
      
      // Check if message contains a feature keyword
      const hasFeatureKeyword = featureKeywords.some(keyword => lowerMessage.includes(keyword));
      
      // Check if already asking for comparison
      const isAlreadyComparing = lowerMessage.includes('compare') || 
                                 lowerMessage.includes('vs') || 
                                 lowerMessage.includes('versus') ||
                                 lowerMessage.includes('difference between');
      
      // Only auto-enhance to comparison if:
      // 1. Two policies were recently compared
      // 2. Message has a feature keyword
      // 3. User is NOT already asking for comparison
      // 4. User is NOT explicitly asking for general info
      // 5. Message is specific about "tell me about" or "more about" (contextual to compared policies)
      const isContextualFeatureQuery = (lowerMessage.includes('tell me about') || 
                                        lowerMessage.includes('tell me more about') ||
                                        lowerMessage.includes('more about') ||
                                        lowerMessage.includes('about the'));
      
      // NOTE: Frontend question rewriting disabled — the backend Smart Question
      // Generator now handles single-policy vs comparison detection and generates
      // tailored questions. Sending the original user question preserves intent
      // (e.g., "tell me about copayment in tata" stays as-is instead of being
      // rewritten to "Compare Copayment between Policy A and Policy B").

      if (hasFeatureKeyword) {
        console.log('ℹ️ Feature question detected, but keeping as general query');
        console.log('   - Has compared policies:', !!lastComparedPolicies);
        console.log('   - Wants general info:', wantsGeneralInfo);
        console.log('   - Is contextual:', isContextualFeatureQuery);
      }
    }
    
    // Generate ID for user message
    const userMessageId = generateMessageId();

    // Add user message immediately (show original message, not enhanced)
    setChatHistories((prevHistories) =>
      prevHistories.map((chat) =>
        chat.id === targetChatId
          ? {
              ...chat,
              messages: [...chat.messages, { id: userMessageId, text: message, sender }],
              // Update title if it's the first user message in a new chat or if title is generic
              title:
                chat.title === 'New Chat' && sender === 'user'
                  ? message.substring(0, 30) + (message.length > 30 ? '...' : '')
                  : chat.title,
              context:
                sender === 'user' && !chat.context?.initialQuestion && !chat.messages.some((msg) => msg.sender === 'user')
                  ? { ...chat.context, initialQuestion: message }
                  : chat.context
            }
          : chat
      )
    );
    
    // If this is a user message, call Chat API for bot response
    if (sender === 'user') {
      // Show "thinking..." message
      const thinkingMessageId = generateMessageId();
      setChatHistories((prevHistories) =>
        prevHistories.map((chat) =>
          chat.id === targetChatId
            ? {
                ...chat,
                messages: [...chat.messages, { id: thinkingMessageId, text: '...', sender: 'bot' }]
              }
            : chat
        )
      );
      
      try {
        // Get current policy context (if available)
        const selectedPolicyIds = [];
        const targetChatState = chatSnapshot || chatHistories.find((chat) => chat.id === targetChatId);
        const chatContext = chatContextOverride || targetChatState?.context || null;
        
        // Use auto-selected policies if this is a feature-specific query
        if (autoSelectedPolicyIds.length > 0) {
          selectedPolicyIds.push(...autoSelectedPolicyIds);
        }
        // Otherwise, collect policy IDs from various sources
        else if (chatContext && Array.isArray(chatContext.policies) && chatContext.policies.length > 0) {
          selectedPolicyIds.push(...chatContext.policies.map((policy) => policy.id));
        }
        else if (policiesToCompare && policiesToCompare.length > 0) {
          selectedPolicyIds.push(...policiesToCompare.map(p => p.id));
        } else if (policyForAdvice) {
          selectedPolicyIds.push(policyForAdvice.id);
        }
        
        // Get chat history for context
        const baseMessages = (targetChatState?.messages || []).filter((msg) => msg.id !== thinkingMessageId);
        const chatHistory = [...baseMessages, { id: generateMessageId(), text: message, sender }].map(msg => ({
          role: msg.sender,
          content: msg.text
        }));
        
        // Call unified Chat API with intent-based routing (use enhanced message)
        const chatResponse = await chatWithAI(
          enhancedMessage, 
          selectedPolicyIds, 
          chatHistory,
          {}, // config
          user?.user?.id // userId
        );
        
        // Replace thinking message with actual response
        setChatHistories((prevHistories) =>
          prevHistories.map((chat) =>
            chat.id === targetChatId
              ? {
                  ...chat,
                  messages: chat.messages.map(msg =>
                    msg.id === thinkingMessageId
                      ? {
                          ...msg,
                          text: chatResponse.response,
                          followUpQuestions: chatResponse.followUpQuestions,
                          intent: chatResponse.intent,
                          comparisonType: chatResponse.comparisonType,
                          individualAnswers: chatResponse.individualAnswers,
                          isClarification: chatResponse.isClarification || false,
                          suggestedQuestions: chatResponse.suggestedQuestions || [],
                        }
                      : msg
                  )
                }
              : chat
          )
        );

        // NEW: Save chat to backend
        // Reconstruct chat state to save
        const updatedBotMessage = {
           id: thinkingMessageId,
           text: chatResponse.response,
           followUpQuestions: chatResponse.followUpQuestions,
           sender: 'bot',
           intent: chatResponse.intent,
           comparisonType: chatResponse.comparisonType,
           individualAnswers: chatResponse.individualAnswers,
           isClarification: chatResponse.isClarification || false,
           suggestedQuestions: chatResponse.suggestedQuestions || [],
        };
        
        const userMessage = { id: userMessageId, text: message, sender: 'user' };
        
        // baseMessages came from targetChatState which was fetched before user message was added to state
        const messagesToSave = [...baseMessages, userMessage, updatedBotMessage];
        
        // Calculate title same way as in setChatHistories
        const newTitle = (targetChatState?.title === 'New Chat' && sender === 'user')
             ? message.substring(0, 30) + (message.length > 30 ? '...' : '')
             : targetChatState?.title || 'New Chat';

        saveChatToBackend({
            id: targetChatId,
            title: newTitle,
            messages: messagesToSave,
            context: targetChatState?.context
        });

        // Save compared policies for future feature-specific queries
        if (chatResponse.intent === 'COMPARISON' && selectedPolicyIds.length >= 2) {
          const comparedPolicies = selectedPolicyIds.map(id => {
            // Find policy details from policiesToCompare or policiesData
            const policy = policiesToCompare?.find(p => p.id === id) || 
                          chatContext?.policies?.find(p => p.id === id) ||
                          policiesData.find(p => p.id === id);
            return policy ? { id: policy.id, name: policy.name } : null;
          }).filter(p => p !== null);
          
          if (comparedPolicies.length >= 2) {
            setLastComparedPolicies(comparedPolicies);
            console.log('💾 Saved compared policies for feature queries:', comparedPolicies.map(p => p.name).join(', '));
          }
        }
        
        // Log intent for debugging
        console.log('🎯 Intent classified as:', chatResponse.intent);
        if (chatResponse.classification) {
          console.log('📊 Classification confidence:', chatResponse.classification.confidence);
        }
        
        // Auto-open Policy Features panel if backend signals to do so
        if (chatResponse.openPolicyFeatures) {
          console.log('🎨 Auto-opening Policy Features panel...');
          setShowChatPolicyFeaturesDropdown(true);
        }
        
      } catch (error) {
        console.error('Error getting Chat API response:', error);
        
        // Handle Payment/Limit Errors
        if (error.status === 402) { // Payment Required
             setShowPaymentModal(true);
             
             setChatHistories((prevHistories) =>
              prevHistories.map((chat) =>
                chat.id === targetChatId
                  ? {
                      ...chat,
                      messages: chat.messages.map(msg =>
                        msg.id === thinkingMessageId
                          ? { ...msg, text: 'You have reached your free limit of 10 questions. Please upgrade to continue.', isError: true }
                          : msg
                      )
                    }
                  : chat
              )
            );
            return;
        }
        
        if (error.status === 403) { // Limit Reached
             alert("You have reached the monthly limit of 500 questions.");
             setChatHistories((prevHistories) =>
              prevHistories.map((chat) =>
                chat.id === targetChatId
                  ? {
                      ...chat,
                      messages: chat.messages.map(msg =>
                        msg.id === thinkingMessageId
                          ? { ...msg, text: 'Monthly limit reached.', isError: true }
                          : msg
                      )
                    }
                  : chat
              )
            );
            return;
        }

        // Replace thinking message with error message
        setChatHistories((prevHistories) =>
          prevHistories.map((chat) =>
            chat.id === targetChatId
              ? {
                  ...chat,
                  messages: chat.messages.map(msg =>
                    msg.id === thinkingMessageId
                      ? { ...msg, text: 'Sorry, I encountered an error processing your question. Please try again.' }
                      : msg
                  )
                }
              : chat
          )
        );
      }
    }
  };
  
  // Handler for desktop feature clicks
  const handleDesktopFeatureClick = (feature) => {
    setShowChatPolicyFeaturesDropdown(false);

    // If we are not on the chat screen, navigate to it
    if (currentScreen !== 'policyAdvisorChat') {
      navigateTo('policyAdvisorChat');
    }

    // Send a message about the feature (no quotes to avoid underline styling)
    const message = `Can you tell me more about ${feature} in this policy?`;
    handleNewMessage(message, 'user');
  };
  
  // Navigation function to change the current screen
  const navigateTo = (screenName, data = null, preservePolicies = false) => {
    // Only clear policies if not preserving them
    if (!preservePolicies) {
      setPoliciesToCompare([]);
      setComparisonFeedback('');
      setShowSingleComparison(false); // Close single comparison view
      setExpandedFeatureCategory(null); // Close feature category panel
      setFloatingPolicy(null); // Clear floating policy
      setShowPaymentModal(false); // Close payment modal
      setShowComparePaymentModal(false); // Close compare payment modal
    }

    setCurrentScreen(screenName);

    // Update navigation history - don't add duplicate entries
    setNavigationHistory(prev => {
      const lastScreen = prev[prev.length - 1];
      if (lastScreen !== screenName) {
        // Push a new history state when navigating to a different screen
        if (typeof window !== 'undefined' && window.history) {
          window.history.pushState({ appNavigation: true, screen: screenName }, '');
        }
        return [...prev, screenName];
      }
      return prev;
    });
    
    // Always reset these states when going to home
    if (screenName === 'home') {
      setSelectedPolicyType(null);
      setPoliciesToCompare([]);
      setComparisonFeedback('');
      setInitialPolicyForChat(null);
      setUploadedPolicyFileName(null);
      setShowMenuSidePanel(false);
      setIsDirectChatAccess(false);
      setPolicyForAdvice(null);
      setShowSingleComparison(false);
      setExpandedFeatureCategory(null);
      setShowChatPolicyFeaturesDropdown(false);
      setFloatingPolicy(null);
      setShowPaymentModal(false);
      setShowComparePaymentModal(false);
      setHasSeenComparePaymentModal(false);
      setShowChatHistorySidebar(false);
    }
    
    // Only scroll to top if not directly showing listing below selection
    if (screenName !== 'policyListing') {
        window.scrollTo(0, 0);
    }
    if (screenName === 'policyDetails' && data) {
      setSelectedPolicyId(data); // Set policy ID for details
    } else if (screenName === 'policyListing' && data) {
      setSelectedPolicyType(data); // Set policy type for listings
    }
    
    // Set direct chat access flag when navigating to chat screen
    if (screenName === 'policyAdvisorChat') {
      setIsDirectChatAccess(!selectedPolicyType && policiesToCompare.length === 0);
    } else {
      setIsDirectChatAccess(false);
    }
  };

  // Persist currentScreen to localStorage and sync URL hash when it changes
  useEffect(() => {
    if (typeof window !== 'undefined') {
      // Sync URL hash for pages that support direct access
      if (currentScreen === 'promptEditor') {
        window.location.hash = 'prompt-editor';
      } else if (window.location.hash === '#prompt-editor') {
        window.history.replaceState(null, '', window.location.pathname + window.location.search);
      }
      // Only persist chat-related screens
      if (['policyAdvisorChat', 'policyListing'].includes(currentScreen)) {
        localStorage.setItem('currentScreen', currentScreen);
      } else {
        // Clear saved screen when going to home or auth screens
        localStorage.removeItem('currentScreen');
      }
    }
  }, [currentScreen]);

  // Persist currentChatId to localStorage when it changes
  useEffect(() => {
    if (typeof window !== 'undefined' && currentChatId) {
      // Only persist non-initial chat IDs (actual user sessions)
      if (!currentChatId.startsWith('chat-initial-')) {
        localStorage.setItem('currentChatId', currentChatId);
      }
    }
  }, [currentChatId]);

  // Determines the title to display in the TopBar for the current screen
  const getScreenTitle = () => {
    switch (currentScreen) {
      case 'home': return '';
      case 'signUp': return 'Sign Up';
      case 'policyAdvisorChat': return '';
      case 'policyListing': return selectedPolicyType ? `${selectedPolicyType} Plans` : 'All Recommended Plans'; // Changed to reflect all policies if no type selected
      case 'policyDetails': return 'Policy Details';
      case 'login': return 'Log In';
      case 'uploadDocument': return 'Upload Policy Document'; // New title for upload screen
      case 'payment': return 'Payment'; // New title for payment screen
      case 'aboutUs': return 'About Us';
      default: return '';
    }
  };
  
  // Determines if the back button should be shown based on current screen logic
  const showBackButtonForScreen = () => {
    // Show back button specifically for selectionScreen, but hide for home/auth screens
    if (currentScreen === 'home' || currentScreen === 'signUp' || currentScreen === 'login') {
      return false;
    }
    return true; // For other screens, generally show back button
  };
  
  // Determines if the auth buttons should be shown in the TopBar
  const showAuthButtonsForScreen = () => {
    return currentScreen === 'home';
  };
  
  // Determines if the close button should be shown in the TopBar
  // Note: showMenuSidePanel is excluded because MenuSidePanel has its own close button
  const showCloseButtonForScreen = () => {
    return currentScreen === 'policyAdvisorChat' && (
      expandedFeatureCategory || 
      showSingleComparison || 
      showComparisonSidePanel ||
      showPaymentModal ||
      showComparePaymentModal
    );
  };
  
  // FIXED: Handle clicking "Check My Policy Free" button on HomeScreen
  const handleCheckMyPolicyFromHome = () => {
    // Reset selections
    setSelectedPolicyType(null);
    setPoliciesToCompare([]);
    setComparisonFeedback('');
    setPolicyForAdvice(null);
    setShowSingleComparison(false);
    setExpandedFeatureCategory(null);
    setFloatingPolicy(null);
    setShowPaymentModal(false);
    setShowComparePaymentModal(false);
    setHasSeenComparePaymentModal(false);
    
    // Navigate directly to chat screen first
    navigateTo('policyAdvisorChat');
    
    // Then start a new chat session after navigation to prevent flicker
    setTimeout(() => {
      handleNewChat();
    }, 0);
  };
  
  // Handle clicking "Explore Policy Types" button on HomeScreen
  const handleExplorePolicyTypesFromHome = () => {
    // Reset selections
    setSelectedPolicyType(null);
    setPoliciesToCompare([]);
    setComparisonFeedback('');
    setPolicyForAdvice(null);
    setShowSingleComparison(false);
    setExpandedFeatureCategory(null);
    setFloatingPolicy(null);
    setShowPaymentModal(false);
    setShowComparePaymentModal(false);
    setHasSeenComparePaymentModal(false);
    
    // Navigate to policy listing screen
    navigateTo('policyListing');
  };
  
  // UPDATED: handleMenuClick function to use the new navigation function
  const handleMenuClick = () => {
    // If opening menu, close other panels first
    if (!showMenuSidePanel) {
      setShowChatHistorySidebar(false);
      setShowComparisonSidePanel(false);
      setShowSingleComparison(false);
      setExpandedFeatureCategory(null);
      setShowChatPolicyFeaturesDropdown(false);
      // Push history state for the open panel
      if (typeof window !== 'undefined' && window.history) {
        window.history.pushState({ appNavigation: true, panel: 'menu', screen: currentScreen }, '');
      }
    }
    // Toggle the side panel instead of navigating to a new screen
    setShowMenuSidePanel(prev => !prev);
  };
  const handleDocumentUploadSuccess = (fileName) => {
    setUploadedPolicyFileName(fileName);
    navigateTo('policyAdvisorChat');
    handleNewChat([], fileName);
  };
  
  // Handles back button clicks (TopBar back and browser/mobile back)
  // Priority: modals → sidebars/overlays → panels/dropdowns → screen navigation
  const handleBackClick = () => {
    // LEVEL 1: Modals (block everything beneath)
    if (showFeedbackModal) {
      setShowFeedbackModal(false);
      navigateTo('home');
      return;
    }

    if (showSubscriptionModal) {
      setShowSubscriptionModal(false);
      return;
    }
    
    if (showProfileModal) {
      setShowProfileModal(false);
      return;
    }

    if (showPaymentModal) {
      setShowPaymentModal(false);
      return;
    }

    if (showComparePaymentModal) {
      setShowComparePaymentModal(false);
      return;
    }

    // LEVEL 2 & 3: Sidebars / panels / dropdowns on chat screen
    if (currentScreen === 'policyAdvisorChat') {
      // Chat history sidebar
      if (showChatHistorySidebar) {
        setShowChatHistorySidebar(false);
        return;
      }

      // Policy selection menu side panel
      if (showMenuSidePanel) {
        setShowMenuSidePanel(false);
        return;
      }

      // Desktop / mobile comparison panels
      if (showComparisonSidePanel) {
        setShowComparisonSidePanel(false);
        return;
      }

      if (showSingleComparison) {
        setShowSingleComparison(false);
        return;
      }

      // Expanded policy features panel
      if (expandedFeatureCategory) {
        setExpandedFeatureCategory(null);
        return;
      }

      // Chat policy features dropdown
      if (showChatPolicyFeaturesDropdown) {
        setShowChatPolicyFeaturesDropdown(false);
        return;
      }
    }

    // LEVEL 4: Screen navigation - go to home directly from chat
    // This provides a more predictable UX than relying on browser history
    if (currentScreen !== 'home') {
      if (currentScreen === 'policyAdvisorChat'
          && !feedbackShownForChats.current.has(currentChatId)) {
        feedbackShownForChats.current.add(currentChatId);
        setShowFeedbackModal(true);
        return;
      }
      navigateTo('home');
    }
  };

  // Helper function to count open panels/modals
  const getOpenPanelsCount = () => {
    let count = 0;
    if (showSubscriptionModal) count++;
    if (showProfileModal) count++;
    if (showPaymentModal) count++;
    if (showComparePaymentModal) count++;
    if (showChatHistorySidebar) count++;
    if (showMenuSidePanel) count++;
    if (showComparisonSidePanel) count++;
    if (showSingleComparison) count++;
    if (expandedFeatureCategory) count++;
    if (showChatPolicyFeaturesDropdown) count++;
    return count;
  };

  // Initialize browser back button integration
  useEffect(() => {
    if (typeof window === 'undefined' || !window.history) return;

    // Initialize history state only once at app start
    if (!window.history.state || !window.history.state.appNavigationInitialized) {
      // Replace current state to mark we've initialized
      window.history.replaceState(
        { appNavigationInitialized: true, appNavigation: true, screen: currentScreen },
        ''
      );
    }
  }, []);

  useEffect(() => {
    if (typeof window === 'undefined' || !window.history) return;

    const handlePopState = (event) => {
      // Handle browser back button
      if (event.state && event.state.appNavigation) {
        // Dismiss feedback modal if open — go home without pushing history
        // (popstate already moved the history pointer back)
        if (showFeedbackModal) {
          setShowFeedbackModal(false);
          const newHistory = [...navigationHistory];
          newHistory.pop();
          setNavigationHistory(newHistory);
          setCurrentScreen('home');
          setSelectedPolicyType(null);
          setPoliciesToCompare([]);
          setComparisonFeedback('');
          setInitialPolicyForChat(null);
          setUploadedPolicyFileName(null);
          setShowMenuSidePanel(false);
          setIsDirectChatAccess(false);
          setPolicyForAdvice(null);
          setShowSingleComparison(false);
          setExpandedFeatureCategory(null);
          setShowChatPolicyFeaturesDropdown(false);
          setFloatingPolicy(null);
          setShowPaymentModal(false);
          setShowComparePaymentModal(false);
          setHasSeenComparePaymentModal(false);
          setShowChatHistorySidebar(false);
          return;
        }

        // Check if this is a panel-specific state
        if (event.state.panel) {
          // Close the specific panel that was opened
          switch (event.state.panel) {
            case 'chatHistory':
              setShowChatHistorySidebar(false);
              break;
            case 'menu':
              setShowMenuSidePanel(false);
              break;
            case 'policyFeatures':
              setShowChatPolicyFeaturesDropdown(false);
              break;
            default:
              break;
          }
        } else if (getOpenPanelsCount() > 0) {
          // Legacy handling: Close all open modals/panels if any are open
          setShowSubscriptionModal(false);
          setShowProfileModal(false);
          setShowPaymentModal(false);
          setShowComparePaymentModal(false);
          setShowChatHistorySidebar(false);
          setShowMenuSidePanel(false);
          setShowComparisonSidePanel(false);
          setShowSingleComparison(false);
          setExpandedFeatureCategory(null);
          setShowChatPolicyFeaturesDropdown(false);
        } else if (event.state.screen && navigationHistory.length > 1) {
          // Intercept chat-to-home navigation to show feedback modal
          if (currentScreen === 'policyAdvisorChat'
              && !feedbackShownForChats.current.has(currentChatId)) {
            feedbackShownForChats.current.add(currentChatId);
            // Re-push history state so browser back isn't consumed
            window.history.pushState({ appNavigation: true, screen: currentScreen }, '');
            setShowFeedbackModal(true);
            return;
          }

          // Navigate to the previous screen in history
          const newHistory = [...navigationHistory];
          newHistory.pop();
          setNavigationHistory(newHistory);

          const previousScreen = newHistory[newHistory.length - 1] || 'home';
          setCurrentScreen(previousScreen);

          // Reset states when going to home
          if (previousScreen === 'home') {
            setSelectedPolicyType(null);
            setPoliciesToCompare([]);
            setComparisonFeedback('');
            setInitialPolicyForChat(null);
            setUploadedPolicyFileName(null);
            setShowMenuSidePanel(false);
            setIsDirectChatAccess(false);
            setPolicyForAdvice(null);
            setShowSingleComparison(false);
            setExpandedFeatureCategory(null);
            setShowChatPolicyFeaturesDropdown(false);
            setFloatingPolicy(null);
            setShowPaymentModal(false);
            setShowComparePaymentModal(false);
            setHasSeenComparePaymentModal(false);
            setShowChatHistorySidebar(false);
          }
        }
      }
    };

    window.addEventListener('popstate', handlePopState);
    return () => {
      window.removeEventListener('popstate', handlePopState);
    };
  }, [
    navigationHistory, showSubscriptionModal, showProfileModal, showPaymentModal,
    showComparePaymentModal, showChatHistorySidebar, showMenuSidePanel,
    showComparisonSidePanel, showSingleComparison, expandedFeatureCategory,
    showChatPolicyFeaturesDropdown, showFeedbackModal, currentScreen, currentChatId
  ]);
  
  // Handle close button click in TopBar
  const handleCloseClick = () => {
    if (currentScreen === 'policyAdvisorChat') {
      // Close all side panels
      setShowMenuSidePanel(false);
      setExpandedFeatureCategory(null);
      setShowSingleComparison(false);
      setShowComparisonSidePanel(false);
      setShowChatPolicyFeaturesDropdown(false);
      setShowPaymentModal(false);
      setShowComparePaymentModal(false);
      setShowChatHistorySidebar(false);
    }
  };
  
  // UPDATED: handleCompareClick function to only toggle policy selection without navigating to chat
  const handleCompareClick = (policyObjectToCompare) => {
    // If the policy being compared is the same as the current policyForAdvice, 
    // reset the policyForAdvice state to remove the highlight
    if (policyForAdvice && policyForAdvice.id === policyObjectToCompare.id) {
      setPolicyForAdvice(null);
    }
    
    const isAlreadySelected = policiesToCompare.some(p => p.id === policyObjectToCompare.id);
    let updatedSelection;

    if (isAlreadySelected) {
      // Remove policy from selection
      updatedSelection = policiesToCompare.filter(p => p.id !== policyObjectToCompare.id);
      setComparisonFeedback(updatedSelection.length > 0 
        ? `${updatedSelection.length} ${updatedSelection.length === 1 ? 'policy' : 'policies'} selected.`
        : '');
    } else {
      // Add policy to selection
      if (policiesToCompare.length >= 5) {
        setComparisonFeedback("You can compare a maximum of 5 policies. Please deselect one to add another.");
        return;
      }
      updatedSelection = [...policiesToCompare, policyObjectToCompare];
      setComparisonFeedback(`${updatedSelection.length} ${updatedSelection.length === 1 ? 'policy' : 'policies'} selected.`);
    }

    // Update selection state without navigating to chat
    setPoliciesToCompare(updatedSelection);
    
    // If 2+ policies selected, update lastComparedPolicies for potential comparison
    if (updatedSelection.length >= 2) {
      setLastComparedPolicies(updatedSelection.map(p => ({ id: p.id, name: p.name })));
    } else {
      setLastComparedPolicies(null);
    }
  };
  const handleClearComparison = () => {
      setPoliciesToCompare([]);
      setComparisonFeedback('');
      setPolicyForAdvice(null);
      setShowSingleComparison(false);
      setFloatingPolicy(null);
      setLastComparedPolicies(null);
      setUploadedPolicyFileName(null);

      handleNewChat([], null, { policyTypeOverride: null });
      navigateTo('policyAdvisorChat', null, true);
  };
  
  const handleChatWithPoliciesContext = (policies, uploadedDocName = null, customMessage = null) => { // Renamed function and added uploadedDocName
        // Check if user is subscribed when trying to compare/chat with policies (premium feature)
        if (policies.length >= 1 && !isSubscribed) {
          // Show subscription modal for free users - keep policy panel open
          setShowSubscriptionModal(true);
          return;
        }

        // For premium users, close the policy panel and proceed
        setShowMenuSidePanel(false);

        let message = customMessage; // Use custom message if provided

        // If no custom message, create one based on policies and uploaded document
        if (!message) {
            if (policies.length === 0) {
                message = `I'm looking for general advice on insurance policies. Can you help me?`;
            } else {
                // Format policy names without quotes for the new friendly message format
                const policyNames = policies.map(p => p.name);

                if (policies.length === 1 && uploadedDocName) {
                    message = `Hello! I see you're comparing ${policyNames[0]} and your uploaded document "${uploadedDocName}". What would you like to know about these policies?`;
                } else if (policies.length === 1) {
                    message = `Hello! I see you're looking at ${policyNames[0]}. What would you like to know about this policy?`;
                } else if (uploadedDocName) {
                    message = `Hello! I see you're comparing ${policyNames.join(' and ')} along with your uploaded document "${uploadedDocName}". What would you like to know about these policies?`;
                } else {
                    // New friendly message format for comparison
                    message = `Hello! I see you're comparing ${policyNames.join(' and ')}. What would you like to know about these ${policies.length === 2 ? 'two' : policies.length} policies?`;
                }
            }
        }

        // Create new chat session and navigate to chat
        handleNewChat(policies, uploadedDocName);
        navigateTo('policyAdvisorChat', null, true);

        // Clear any prefilled message - let user type their own question
        setPrefillMessage('');
    };
    
  // currentPolicy needs to be defined at the top level of the App component
  const currentPolicy = selectedPolicyId ? policiesData.find(p => p.id === selectedPolicyId) : null;
  
  // Handler for getting unbiased advice with toggle functionality
  const handleGetAdvice = (policy) => {
    // Check if user is subscribed (premium feature)
    if (!isSubscribed) {
      // Show subscription modal for free users - keep policy panel open
      setShowSubscriptionModal(true);
      return;
    }
    
    // For premium users, proceed with normal flow
    // CHECK: Is this the same policy already selected?
    if (policyForAdvice && policyForAdvice.id === policy.id) {
      // TOGGLE OFF - Second click on same policy
      // Keep the menu side panel open, unselect the policy and open general chat
      setPolicyForAdvice(null);
      setFloatingPolicy(null);
      
      // Open general chat with no policy selected
      handleNewChat([], null, { skipInitialMessage: false });
      navigateTo('policyAdvisorChat', null, true);
      // NOTE: Menu side panel stays open for easy policy browsing
    } else {
      // TOGGLE ON - First click or different policy
      // Close the side panel before navigation (critical for mobile)
      setShowMenuSidePanel(false);
      
      // Set the policy for advice highlighting
      setPolicyForAdvice(policy);
      handleNewChat([policy], null, { skipInitialMessage: true, initialPolicyId: policy.id });
      
      // Set floating policy button
      setFloatingPolicy(policy);
      
      // Navigate to chat screen LAST
      navigateTo('policyAdvisorChat', null, true);
    }
  };
  
  // Handler for clicking policy name in chat
  const handlePolicyNameClick = (policy) => {
    // Close the side panel FIRST before navigation (critical for mobile)
    setShowMenuSidePanel(false);
    handleNewChat([policy], null, { skipInitialMessage: true, initialPolicyId: policy.id, policyForAdviceId: policy.id });
    navigateTo('policyAdvisorChat', null, true);
  };
  
  // Feedback modal handlers
  const handleFeedbackSubmit = (rating, feedbackText) => {
    setShowFeedbackModal(false);
    console.log('Feedback:', { chatId: currentChatId, rating, feedbackText });
    setFeedbackToast(true);
    setTimeout(() => setFeedbackToast(false), 3000);
    navigateTo('home');
  };

  const handleFeedbackSkip = () => {
    setShowFeedbackModal(false);
    navigateTo('home');
  };

  // Handler for going back to home from chat
  const handleBackToHome = () => {
    if (currentScreen === 'policyAdvisorChat'
        && !feedbackShownForChats.current.has(currentChatId)) {
      feedbackShownForChats.current.add(currentChatId);
      setShowFeedbackModal(true);
      return;
    }
    navigateTo('home');
  };
  
  // Handler for navigating to payment screen
  const handlePaymentScreenClick = () => {
    navigateTo('payment');
  };
  
  // Handler for successful payment
  const handlePaymentSuccess = () => {
    // Navigate back to chat with success message
    navigateTo('policyAdvisorChat');
    handleNewMessage("Payment successful! You now have access to premium policy comparison features. How would you like to proceed?", 'bot');
  };
  
  // Handler for feature clicks in comparison panel
  const handleFeatureClick = (feature) => {
    let message = '';
    
    // Check if we have policies in comparison
    if (policiesToCompare && policiesToCompare.length > 0) {
      // If only one policy, set it as the active policy for chat
      if (policiesToCompare.length === 1) {
        setInitialPolicyForChat(policiesToCompare[0]);
        // For single policy, ask about that specific policy (no quotes to avoid underline styling)
        message = `Can you tell me more about ${feature} in this policy?`;
      }
      // For multiple policies, ask for comparison
      else {
        // Convert feature name to lowercase for natural language (e.g., "Copayment" -> "copayment")
        const featureLower = feature.toLowerCase();
        message = `Can you compare the ${featureLower}?`;
      }
      // Navigate to chat if not already there
      if (currentScreen !== 'policyAdvisorChat') {
        navigateTo('policyAdvisorChat');
      }
    } else {
      // No policies selected, general question (no quotes to avoid underline styling)
      message = `Can you tell me more about ${feature}?`;
    }
    
    // Send a message to the chat about this feature
    handleNewMessage(message, 'user');
  };
  
  // Handler for feature icon clicks from TopBar
  const handleFeatureIconClick = (featureCategory) => {
    // Set the expanded feature category to open the side panel
    setExpandedFeatureCategory(featureCategory);
    
    // If we're not already on the chat screen, navigate to it
    if (currentScreen !== 'policyAdvisorChat') {
      navigateTo('policyAdvisorChat');
    }
  };
  // Handler for chat policy features button click
  const handleChatPolicyFeaturesClick = () => {
    // If opening features dropdown, close other panels first
    if (!showChatPolicyFeaturesDropdown) {
      setShowChatHistorySidebar(false);
      setShowMenuSidePanel(false);
      setShowComparisonSidePanel(false);
      setShowSingleComparison(false);
      setExpandedFeatureCategory(null);
      // Push history state for the open panel
      if (typeof window !== 'undefined' && window.history) {
        window.history.pushState({ appNavigation: true, panel: 'policyFeatures', screen: currentScreen }, '');
      }
    }
    setShowChatPolicyFeaturesDropdown(!showChatPolicyFeaturesDropdown);
  };
  
  // Handler for showing compare payment modal
  const handleShowComparePaymentModal = () => {
    setShowComparePaymentModal(true);
  };
  // Handler for compare payment option selection
  const handleComparePaymentOptionSelected = (option) => {
    setShowComparePaymentModal(false);
    
    if (option === 'free') {
      // For free option, show the split view comparison
      setShowSingleComparison(true);
    } else if (option === 'subscription') {
      // For subscription option, navigate to payment screen
      navigateTo('payment');
    }
  };
  // Handler for selecting a chat from history
  const handleSelectChat = (chatId) => {
    const selectedChat = chatHistories.find(chat => chat.id === chatId) || null;
    setCurrentChatId(chatId);
    applyChatContext(selectedChat ? selectedChat.context : null);
    setShowMenuSidePanel(false);
    setShowChatHistorySidebar(false);

    if (currentScreen !== 'policyAdvisorChat') {
      navigateTo('policyAdvisorChat', null, true);
    }
  };
  
  // Handler for toggling chat history sidebar
  const handleToggleChatHistorySidebar = () => {
    // If opening chat history, close other panels first
    if (!showChatHistorySidebar) {
      setShowMenuSidePanel(false);
      setShowComparisonSidePanel(false);
      setShowSingleComparison(false);
      setExpandedFeatureCategory(null);
      setShowChatPolicyFeaturesDropdown(false);
      // Push history state for the open panel
      if (typeof window !== 'undefined' && window.history) {
        window.history.pushState({ appNavigation: true, panel: 'chatHistory', screen: currentScreen }, '');
      }
    }
    setShowChatHistorySidebar(!showChatHistorySidebar);
  };

  // Handler for opening a general chat (clears policy selection, starts fresh)
  const handleOpenGeneralChat = () => {
    // Clear policy selection
    setPoliciesToCompare([]);
    setPolicyForAdvice(null);
    setUploadedPolicyFileName(null);

    // Create a new general chat
    handleNewChat([], null, { skipInitialMessage: false });

    // Close sidebar and navigate to chat
    setShowChatHistorySidebar(false);
    if (currentScreen !== 'policyAdvisorChat') {
      navigateTo('policyAdvisorChat', null, true);
    }
  };

  // Handler for deleting a single chat session
  const handleDeleteChat = async (chatId) => {
    // Remove from local state
    setChatHistories(prev => prev.filter(chat => chat.id !== chatId));

    // If this was the current chat, switch to another
    if (currentChatId === chatId) {
      localStorage.removeItem('currentChatId');
      const remainingChats = chatHistories.filter(chat => chat.id !== chatId);
      if (remainingChats.length > 0) {
        setCurrentChatId(remainingChats[0].id);
        applyChatContext(remainingChats[0].context);
      } else {
        // Create a new empty chat
        handleNewChat([], null, { skipInitialMessage: false });
      }
    }

    // If user is logged in, delete from backend
    if (user?.user?.id) {
      try {
        await fetch(`${API_BASE_URL}/user/chats/${user.user.id}/${chatId}`, {
          method: 'DELETE',
        });
      } catch (error) {
        console.error('Failed to delete chat from backend:', error);
      }
    }
  };

  // Handler for clearing all chat history
  const handleClearAllChats = async () => {
    // Clear local state
    setChatHistories([]);
    localStorage.removeItem('currentChatId');

    // Create a new empty chat
    handleNewChat([], null, { skipInitialMessage: false });

    // If user is logged in, delete all from backend
    if (user?.user?.id) {
      try {
        await fetch(`${API_BASE_URL}/user/chats/${user.user.id}`, {
          method: 'DELETE',
        });
      } catch (error) {
        console.error('Failed to clear chat history from backend:', error);
      }
    }
  };

  // Handler for About Us navigation
  const handleAboutUsClick = () => {
    navigateTo('aboutUs');
  };
  
  // Handler for FAQ scroll on home page
  const handleFaqClick = () => {
    const faqSection = document.getElementById('faq-section');
    if (faqSection) {
      faqSection.scrollIntoView({ 
        behavior: 'smooth', 
        block: 'start'
      });
    }
  };
  
  // Handler for mobile check my policy button click (swapped functionality)
  // Handler for mobile policy features button click
  const handleMobilePolicyFeaturesClick = () => {
    // If opening features dropdown, close other panels first
    if (!showChatPolicyFeaturesDropdown) {
      setShowChatHistorySidebar(false);
      setShowMenuSidePanel(false);
      setShowComparisonSidePanel(false);
      setShowSingleComparison(false);
      setExpandedFeatureCategory(null);
      // Push history state for the open panel
      if (typeof window !== 'undefined' && window.history) {
        window.history.pushState({ appNavigation: true, panel: 'policyFeatures', screen: currentScreen }, '');
      }
    }
    setShowChatPolicyFeaturesDropdown(prev => !prev);
  };
  // Renders the appropriate screen component based on currentScreen state
  const renderScreen = () => {
    switch (currentScreen) {
      case 'home':
        return (
          <HomeScreen
            onCheckMyPolicyClick={handleCheckMyPolicyFromHome}
            onExplorePolicyTypesClick={handleExplorePolicyTypesFromHome}
          />
        );
      case 'signUp':
        return <SignUpScreen onBack={handleBackClick} onLoginClick={() => navigateTo('login')} />;
      case 'policyAdvisorChat':
        const currentChatData = chatHistories.find(chat => chat.id === currentChatId);
        return (
          <div className="flex h-full w-full">
            <PolicyAdvisorChat
              messages={currentChatData ? currentChatData.messages : []}
              initialBotMessageText={getInitialBotMessageText(selectedPolicyType, policiesToCompare, uploadedPolicyFileName)}
              onSendMessage={handleNewMessage}
              onMenuClick={handleMenuClick}
              selectedPolicyType={selectedPolicyType}
              setSelectedPolicyType={setSelectedPolicyType}
              policiesToCompare={policiesToCompare}
              onClearComparison={handleClearComparison}
              onCompareClick={handleCompareClick}
              initialPolicyForChat={initialPolicyForChat}
              onPolicyNameClick={handlePolicyNameClick}
              onBackToHome={handleBackToHome}
              onGetAdvice={handleGetAdvice}
              onUploadDocument={() => navigateTo('uploadDocument')}
              comparisonFeedback={comparisonFeedback}
              showMenuSidePanel={showMenuSidePanel}
              setShowMenuSidePanel={setShowMenuSidePanel}
              onPaymentScreenClick={handlePaymentScreenClick}
              showSingleComparison={showSingleComparison}
              setShowSingleComparison={setShowSingleComparison}
              showComparisonSidePanel={showComparisonSidePanel}
              setShowComparisonSidePanel={setShowComparisonSidePanel}
              onFeatureClick={handleFeatureClick}
              expandedFeatureCategory={expandedFeatureCategory}
              setExpandedFeatureCategory={setExpandedFeatureCategory}
              policiesData={policiesData}  // Pass policiesData
              showChatPolicyFeaturesDropdown={showChatPolicyFeaturesDropdown}
              setShowChatPolicyFeaturesDropdown={setShowChatPolicyFeaturesDropdown}
              floatingPolicy={floatingPolicy} // Pass floating policy state
              onFloatingPolicyClick={handlePolicyNameClick} // Pass floating policy click handler
              showPaymentModal={showPaymentModal} // Pass payment modal state
              setShowPaymentModal={setShowPaymentModal} // Pass payment modal setter
              setPoliciesToCompare={setPoliciesToCompare} // Pass setPoliciesToCompare function
              showComparePaymentModal={showComparePaymentModal} // Pass compare payment modal state
              setShowComparePaymentModal={setShowComparePaymentModal} // Pass compare payment modal setter
              onComparePaymentOptionSelected={handleComparePaymentOptionSelected} // Pass compare payment option handler
              hasSeenComparePaymentModal={hasSeenComparePaymentModal} // Pass hasSeenComparePaymentModal state
              setHasSeenComparePaymentModal={setHasSeenComparePaymentModal} // Pass setHasSeenComparePaymentModal function
              showChatHistorySidebar={showChatHistorySidebar} // Pass chat history sidebar state
              setShowChatHistorySidebar={setShowChatHistorySidebar} // Pass chat history sidebar setter
              chatHistories={chatHistories} // Pass chat histories
              currentChatId={currentChatId} // Pass current chat ID
              onSelectChat={handleSelectChat} // Pass chat selection handler
              userSubscription={userSubscription} // Pass user subscription status
              onChatWithPolicies={handleChatWithPoliciesContext}
              onStartNewChat={(policiesForNewChat = []) => {
                // If policies provided, create chat with those policies, otherwise general chat
                handleNewChat(policiesForNewChat.length > 0 ? policiesForNewChat : [], uploadedPolicyFileName, { skipInitialMessage: false });
                navigateTo('policyAdvisorChat', null, true);
              }}
              user={user}
              onProfileClick={() => setShowProfileModal(true)}
              prefillMessage={prefillMessage}
              setPrefillMessage={setPrefillMessage}
              onOpenGeneralChat={handleOpenGeneralChat}
              onDeleteChat={handleDeleteChat}
              onClearAllChats={handleClearAllChats}
            />
          </div>
        );
      case 'policyListing': // This case is now specifically for direct menu navigation
        return <PolicyListingScreen
          onBack={handleBackClick}
          onGetAdvice={handleGetAdvice}
          policyType={selectedPolicyType}
          onSelectPolicyType={setSelectedPolicyType}
          showCancelButton={false}
          onCancel={() => navigateTo('policyAdvisorChat')} // Go back to chat when cancel is clicked
          onUploadDocument={() => navigateTo('uploadDocument')} // Pass new handler
          onCompareClick={handleCompareClick}
          comparisonFeedback={comparisonFeedback}
          policiesToCompare={policiesToCompare}
          onClearComparison={handleClearComparison} // Pass clear comparison handler
          onInitiateSelectedComparison={(policies) => {
            // For comparison, navigate to chat with initial welcome message including Compare button
            handleNewChat(policies, uploadedPolicyFileName, { skipInitialMessage: false });
            navigateTo('policyAdvisorChat', null, true);
          }}
          policiesData={policiesData}  // Pass policiesData
        />;
      case 'policyDetails':
        return <PolicyDetailScreen
            policy={currentPolicy} // currentPolicy is now defined at App level
            onBack={handleBackClick}
            onTalkToAdvisor={(policy) => handleChatWithPoliciesContext([policy])} // Pass the policy to the new handler
            comparisonFeedback={comparisonFeedback}
            policiesToCompareCount={policiesToCompare.length}
        />;
      case 'uploadDocument': // New case for upload screen (single general upload)
        return <UploadDocumentScreen
            onBack={handleBackClick}
            onDocumentUpload={handleDocumentUploadSuccess}
        />;
      case 'payment-info': // Payment information and plan details
        return <PaymentInfo
            onUpgrade={() => navigateTo('payment')}
            onBack={handleBackClick}
        />;
      case 'payment': // New case for payment screen
        return <PaymentScreen
            policiesToCompare={policiesToCompare}
            onBack={handleBackClick}
            onPaymentSuccess={handlePaymentSuccess}
            onCancel={handleBackClick}
        />;
      case 'login':
        return <LoginScreen 
          onBack={handleBackClick} 
          onLoginSuccess={(userData) => {
            updateUser({ user: userData, token: 'mock-jwt-token' });
            navigateTo('home');
          }} 
        />;
      case 'aboutUs':
        return <AboutUs onBack={handleBackClick} />;
      case 'pricing':
        return <PricingPage
          onBack={handleBackClick}
          onUpgrade={() => {
            setShowSubscriptionModal(true);
          }}
        />;
      case 'promptEditor':
        return <PromptEditor
          onBack={handleBackClick}
          user={user}
        />;
      default:
        return <HomeScreen onCheckMyPolicyClick={handleCheckMyPolicyFromHome} onExplorePolicyTypesClick={handleExplorePolicyTypesFromHome} />;
    }
  };
  
  return (
    <div className={`bg-white flex flex-col items-center font-inter text-gray-800 ${currentScreen === 'policyAdvisorChat' ? 'h-full overflow-hidden' : 'min-h-full'}`}>
      {/* Loading/Error Notifications */}
      {isLoadingPolicies && (
        <LoadingSpinner
          message="Loading policies from backend..."
          className="fixed top-4 right-4 bg-blue-500 text-white px-6 py-3 rounded-lg shadow-lg z-50"
        />
      )}
      {apiError && (
        <div className="fixed top-4 right-4 bg-yellow-500 text-white px-6 py-3 rounded-lg shadow-lg z-50">
          <span>{apiError}</span>
        </div>
      )}
      
      {/* Tailwind CSS CDN Script - This is now placed globally in the HTML for consistent loading */}
      <script src="https://cdn.tailwindcss.com"></script>
      <style>
        {`
          @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');                                                      
          html, body { width: 100%; overflow-x: hidden; }
          body { font-family: 'Inter', sans-serif; }
          /* Custom slider thumb styles */
          input[type="range"]::-webkit-slider-thumb {
            -webkit-appearance: none;
            appearance: none;
            width: 20px;
            height: 20px;
            border-radius: 50%;
            background: var(--thumb-color);
            cursor: pointer;
            box-shadow: 0 0 2px rgba(0,0,0,0.3);
            margin-top: -8px; /* Center thumb vertically */
          }
          input[type="range"]::-moz-range-thumb {
            width: 20px;
            height: 20px;
            border-radius: 50%;
            background: var('--thumb-color);
            cursor: pointer;
            box-shadow: 0 0 2px rgba(0,0,0,0.3);
          }
          /* Custom scrollbar for chat */
          .thin-scrollbar::-webkit-scrollbar {
            width: 6px;
          }
          .thin-scrollbar::-webkit-scrollbar-track {
            background: rgba(15, 23, 42, 0.3);
          }
          .thin-scrollbar::-webkit-scrollbar-thumb {
            background: rgba(148, 163, 184, 0.3);
            border-radius: 3px;
          }
          .thin-scrollbar::-webkit-scrollbar-thumb:hover {
            background: rgba(148, 163, 184, 0.5);
          }
          /* Fade-out animation for success notification */
          @keyframes fade-out {
            0% { opacity: 1; }
            70% { opacity: 1; }
            100% { opacity: 0; }
          }
          .animate-fade-out {
            animation: fade-out 3s ease-in-out forwards;
          }
          /* Gemini response styling */
          .gemini-response {
            width: 100%;
          }
          .gemini-response h3 {
            font-size: 1.1rem;
            font-weight: 600;
            margin-top: 1rem;
            margin-bottom: 0.75rem;
            color: #1f2937;
          }
          .gemini-response p {
            margin-bottom: 1rem;
            line-height: 1.6;
          }
          /* Policy comparison container styling */
          .policy-comparison-container {
            width: 100%;
            overflow-x: hidden;
          }
          .policy-analysis-card {
            max-height: none !important;
            overflow: visible !important;
          }
          .policy-content {
            max-height: none !important;
            overflow: visible !important;
          }
          .comparison-synthesis {
            overflow: visible !important;
          }
          .comparison-synthesis p {
            margin-bottom: 0.75rem;
          }
          .comparison-synthesis ul, .comparison-synthesis ol {
            margin-left: 1.25rem;
            margin-bottom: 0.75rem;
          }
          .comparison-synthesis strong {
            font-weight: 600;
            color: #1f2937;
          }
          /* Ensure flip cards work within policy comparison */
          .policy-content .flip-grid {
            display: grid !important;
          }
          .policy-content .flip-card {
            perspective: 1000px !important;
          }
          .policy-content .flip-inner {
            transform-style: preserve-3d !important;
            transition: transform 0.6s !important;
          }
          .policy-content .flip-card:hover .flip-inner {
            transform: rotateY(180deg) !important;
          }
          .policy-content .flip-front,
          .policy-content .flip-back {
            backface-visibility: hidden !important;
          }
          /* Hide horizontal scrollbar */
          .hide-horizontal-scrollbar {
            -ms-overflow-style: none;
            scrollbar-width: none;
          }
          .hide-horizontal-scrollbar::-webkit-scrollbar {
            display: none;
          }
          /* Marquee animation for desktop suggested questions */
          @keyframes marquee {
            0% { transform: translateX(0%); }
            100% { transform: translateX(-50%); }
          }
          .animate-marquee {
            animation-name: marquee;
            animation-timing-function: linear;
            animation-iteration-count: infinite;
            animation-duration: 30s;
          }
          .group:hover .animate-marquee {
            animation-play-state: paused !important;
          }
          /* Radix UI Accordion animations */
          @keyframes accordion-down {
            from { height: 0; opacity: 0; }
            to { height: var(--radix-accordion-content-height); opacity: 1; }
          }
          @keyframes accordion-up {
            from { height: var(--radix-accordion-content-height); opacity: 1; }
            to { height: 0; opacity: 0; }
          }
          .animate-accordion-down {
            animation: accordion-down 0.2s ease-out;
          }
          .animate-accordion-up {
            animation: accordion-up 0.2s ease-out;
          }
          /* Animated blob for modern home page */
          @keyframes blob {
            0%, 100% { transform: translate(0, 0) scale(1); }
            25% { transform: translate(20px, -50px) scale(1.1); }
            50% { transform: translate(-20px, 20px) scale(0.9); }
            75% { transform: translate(50px, 50px) scale(1.05); }
          }
          .animate-blob {
            animation: blob 20s infinite;
          }
          .animation-delay-2000 {
            animation-delay: 2s;
          }
          .animation-delay-4000 {
            animation-delay: 4s;
          }
        `}
      </style>
      
      {/* TopBar component, always rendered but conditionally shows elements */}
      <TopBar
        showBackButton={showBackButtonForScreen()}
        onBackClick={handleBackClick}
        title={getScreenTitle()}
        showAuthButtons={showAuthButtonsForScreen()}
        onLoginClick={() => navigateTo('login')}
        onSignUpClick={() => navigateTo('signUp')}
        isChatScreen={currentScreen === 'policyAdvisorChat'}
        onToggleChatSidebar={() => setIsChatSidebarOpen(prev => !prev)}
        onMenuClick={handleMenuClick}
        isDirectChatAccess={isDirectChatAccess}
        onFeatureIconClick={currentScreen === 'policyAdvisorChat' ? handleFeatureIconClick : undefined}
        showCloseButton={showCloseButtonForScreen()}
        onCloseClick={handleCloseClick}
        isMenuSidePanelOpen={showMenuSidePanel}
        showPolicyFeaturesDropdown={showChatPolicyFeaturesDropdown}
        setShowPolicyFeaturesDropdown={setShowChatPolicyFeaturesDropdown}
        onDesktopFeatureClick={handleDesktopFeatureClick}
        onChatPolicyFeaturesClick={handleChatPolicyFeaturesClick}
        onToggleChatHistorySidebar={handleToggleChatHistorySidebar}
        onMobilePolicyFeaturesClick={currentScreen === 'policyAdvisorChat' ? handleMobilePolicyFeaturesClick : undefined}
        onAboutUsClick={handleAboutUsClick}
        onHomeClick={handleBackToHome}
        onPricingClick={() => navigateTo('pricing')}
        isAboutUsPage={currentScreen === 'aboutUs'}
        isPricingPage={currentScreen === 'pricing'}
        onFaqClick={currentScreen === 'home' ? handleFaqClick : undefined}
        isHomePage={currentScreen === 'home'}
        onLogout={handleBackToHome}
        onLoginSuccess={handleCheckMyPolicyFromHome}
      />
      
      {/* Main content area, adjusts margin-top to account for the fixed TopBar and handles scrolling */}
      {/* Uses dvh (dynamic viewport height) on mobile to handle browser chrome, falls back to vh on desktop */}
      <div className={`flex-grow w-full ${currentScreen === 'policyAdvisorChat' ? 'mt-12' : 'mt-14 sm:mt-16'} flex flex-col ${
          currentScreen === 'policyAdvisorChat' && isChatSidebarOpen ? 'ml-0 sm:ml-64' : ''
      } ${
          currentScreen !== 'policyAdvisorChat' ? 'p-2 sm:p-4 md:p-6 lg:p-8' : 'h-[calc(100dvh-3rem)] sm:h-[calc(100vh-3rem)] max-h-[calc(100dvh-3rem)] sm:max-h-[calc(100vh-3rem)] overflow-hidden'
      }`}>
        {renderScreen()}
      </div>

      {/* Global Modals */}
      <UserProfileModal
        isOpen={showProfileModal}
        onClose={() => setShowProfileModal(false)}
        user={user?.user}
        onUpdateProfile={handleUpdateProfile}
      />
      
      <SubscriptionModal
        isOpen={showSubscriptionModal}
        onClose={() => setShowSubscriptionModal(false)}
        user={user}
      />

      <FeedbackModal
        isOpen={showFeedbackModal}
        onSubmit={handleFeedbackSubmit}
        onSkip={handleFeedbackSkip}
      />

      {/* Feedback success toast */}
      {feedbackToast && (
        <div className="fixed top-6 left-1/2 -translate-x-1/2 z-[60] animate-fade-out">
          <div className="bg-green-600 text-white px-6 py-3 rounded-xl shadow-lg text-sm font-medium">
            Thank you for your feedback!
          </div>
        </div>
      )}
    </div>
  );
};

export default App;