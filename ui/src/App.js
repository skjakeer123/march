import React, { useState, useEffect, useRef } from 'react';
import { BrowserRouter, Routes, Route, useNavigate, useLocation } from 'react-router-dom';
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

console.log('🔗 API Base URL:', API_BASE_URL);

const fetchPoliciesFromAPI = async () => {
  try {
    console.log('📡 Fetching policies from:', `${API_BASE_URL}/policies?limit=100`);
    const data = await apiRequestJSON(`${API_BASE_URL}/policies?limit=100`, {}, { retries: 2 });
    return Array.isArray(data) ? data : [];
  } catch (error) {
    console.error('Error fetching policies:', error);
    return [];
  }
};

const chatWithAI = async (question, policyIds = [], chatHistory = [], config = {}, userId = null) => {
  try {
    const isComparison = policyIds.length >= 2;
    const timeout = config.timeout || (isComparison ? 60000 : 30000);
    if (isComparison) {
      console.log(`⏱️ Using extended timeout (${timeout / 1000}s) for ${policyIds.length} policy comparison`);
    }
    const data = await apiRequestJSON(
      CHAT_API_URL,
      withJsonBody({ question, policy_ids: policyIds, chat_history: chatHistory, user_id: userId }),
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
    };
  } catch (error) {
    console.error('Error calling Chat API:', error);
    throw error;
  }
};

const chatWithAI_v4 = async (question, policyIds = [], chatHistory = [], config = {}, userId = null) => {
  try {
    const isComparison = policyIds.length >= 2;
    const timeout = config.timeout || (isComparison ? 60000 : 30000);
    const data = await apiRequestJSON(
      CHAT_V4_API_URL,
      withJsonBody({ question, policy_ids: policyIds, chat_history: chatHistory, user_id: userId }),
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
      { retries: 1, timeout: 30000 }
    );
    return { response: data.response, followUpQuestions: data.follow_up_questions || [] };
  } catch (error) {
    console.error('Error calling Gemini API:', error);
    throw error;
  }
};

// ============================================================================
// ScreenWrapper
// ============================================================================
const ScreenWrapper = ({ children, isCentered = false, maxWidthClass = 'max-w-md', backgroundColor = 'bg-white' }) => (
  <div className={`flex flex-col flex-grow w-full rounded-xl shadow-lg border border-gray-200 p-4 sm:p-6 md:p-8 ${maxWidthClass} mx-auto ${isCentered ? 'justify-center items-center' : ''} ${backgroundColor}`}>
    {children}
  </div>
);

// ============================================================================
// SignUpScreen
// ============================================================================
const SignUpScreen = () => {
  const navigate = useNavigate();
  return (
    <ScreenWrapper>
      <div className="w-full flex items-center mb-6 sm:mb-8">
        <button onClick={() => navigate(-1)} className="p-2 mr-4 text-gray-600 hover:bg-gray-200 rounded-full transition-colors duration-200" aria-label="Go back">
          <svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
          </svg>
        </button>
        <h1 className="text-2xl sm:text-3xl md:text-4xl font-semibold text-gray-800 text-center flex-grow">Sign Up</h1>
      </div>
      <div className="flex flex-col items-center flex-grow justify-center w-full space-y-4">
        <input type="text" placeholder="Name" className="w-full max-w-xs p-3 rounded-lg border border-gray-300 focus:outline-none focus:ring-2 focus:ring-cyan-400 font-inter" aria-label="Full name" />
        <input type="password" placeholder="Password" className="w-full max-w-xs p-3 rounded-lg border border-gray-300 focus:outline-none focus:ring-2 focus:ring-cyan-400 font-inter" aria-label="Password" />
        <button className="text-cyan-600 text-sm hover:underline self-end max-w-xs w-full text-right font-inter bg-transparent border-none p-0 cursor-pointer">Forgot Password?</button>
      </div>
      <div className="w-full max-w-xs flex flex-col items-center mt-6 sm:mt-8">
        <button className="bg-cyan-600 hover:bg-cyan-700 text-white font-bold py-3 px-8 rounded-xl shadow-lg transition duration-300 ease-in-out transform hover:scale-105 focus:outline-none focus:ring-4 focus:ring-cyan-300 w-full mb-4" aria-label="Sign up">Sign Up</button>
        <button onClick={() => navigate('/login')} className="bg-cyan-600 hover:bg-cyan-700 text-white font-bold py-3 px-8 rounded-xl shadow-lg transition duration-300 ease-in-out transform hover:scale-105 focus:outline-none focus:ring-4 focus:ring-cyan-300 w-full" aria-label="Log in">Log in</button>
      </div>
    </ScreenWrapper>
  );
};

// ============================================================================
// LoginScreen
// ============================================================================
const LoginScreen = () => {
  const navigate = useNavigate();
  const { updateUser } = useAuth();
  const [phone, setPhone] = useState('');
  const [otp, setOtp] = useState('');
  const [otpSent, setOtpSent] = useState(false);
  const [loading, setLoading] = useState(false);

  const handleSendOtp = async () => {
    if (phone.length < 10) { alert("Please enter a valid 10-digit mobile number"); return; }
    setLoading(true);
    try {
      const response = await apiRequestJSON('/api/auth/otp/send', withJsonBody({ phone }));
      if (response.status === 'success') { setOtpSent(true); alert("OTP sent! (Use 246802 for testing)"); }
    } catch (error) { console.error("OTP Send Error:", error); alert("Failed to send OTP. Please try again."); }
    finally { setLoading(false); }
  };

  const handleVerifyOtp = async () => {
    if (otp.length !== 6) { alert("Please enter a valid 6-digit OTP"); return; }
    setLoading(true);
    try {
      const response = await apiRequestJSON('/api/auth/otp/verify', withJsonBody({ phone, otp }));
      if (response.status === 'success') {
        updateUser({ user: response.user, token: 'mock-jwt-token' });
        navigate('/');
      } else { alert(response.message || "Invalid OTP"); }
    } catch (error) { console.error("OTP Verify Error:", error); alert("Invalid OTP or verification failed."); }
    finally { setLoading(false); }
  };

  return (
    <ScreenWrapper>
      <div className="w-full flex items-center mb-6 sm:mb-8">
        <button onClick={() => navigate(-1)} className="p-2 mr-4 text-gray-600 hover:bg-gray-200 rounded-full transition-colors duration-200" aria-label="Go back">
          <svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
          </svg>
        </button>
        <h1 className="text-2xl sm:text-3xl md:text-4xl font-semibold text-gray-800 text-center flex-grow">{otpSent ? 'Verify OTP' : 'Login with Mobile'}</h1>
      </div>
      <div className="flex flex-col items-center flex-grow justify-center w-full space-y-6 max-w-md mx-auto">
        {!otpSent ? (
          <>
            <div className="w-full">
              <label className="block text-sm font-medium text-gray-700 mb-2">Mobile Number</label>
              <div className="relative">
                <span className="absolute left-3 top-3 text-gray-500 font-medium">+91</span>
                <input type="tel" value={phone} onChange={(e) => setPhone(e.target.value.replace(/\D/g, '').slice(0, 10))} placeholder="Enter 10-digit number" className="w-full pl-12 p-3 rounded-xl border border-gray-300 focus:outline-none focus:ring-2 focus:ring-cyan-400 font-inter text-lg" autoFocus />
              </div>
            </div>
            <button onClick={handleSendOtp} disabled={loading || phone.length < 10} className={`w-full py-3 px-6 rounded-xl font-bold text-white shadow-lg transition duration-300 transform hover:scale-[1.02] ${loading || phone.length < 10 ? 'bg-gray-400 cursor-not-allowed' : 'bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-700 hover:to-blue-700'}`}>
              {loading ? 'Sending...' : 'Get OTP'}
            </button>
          </>
        ) : (
          <>
            <div className="w-full text-center mb-4">
              <p className="text-gray-600">Enter OTP sent to +91 {phone}</p>
              <button onClick={() => setOtpSent(false)} className="text-cyan-600 text-sm hover:underline mt-1">Change Number</button>
            </div>
            <div className="w-full">
              <input type="text" value={otp} onChange={(e) => setOtp(e.target.value.replace(/\D/g, '').slice(0, 6))} placeholder="Enter 6-digit OTP" className="w-full p-3 text-center tracking-[0.5em] text-2xl font-bold rounded-xl border border-gray-300 focus:outline-none focus:ring-2 focus:ring-cyan-400 font-inter" autoFocus />
            </div>
            <button onClick={handleVerifyOtp} disabled={loading || otp.length < 6} className={`w-full py-3 px-6 rounded-xl font-bold text-white shadow-lg transition duration-300 transform hover:scale-[1.02] ${loading || otp.length < 6 ? 'bg-gray-400 cursor-not-allowed' : 'bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-700 hover:to-blue-700'}`}>
              {loading ? 'Verifying...' : 'Verify & Login'}
            </button>
            <p className="text-sm text-gray-500 mt-4">Test OTP: <strong>246802</strong></p>
          </>
        )}
      </div>
    </ScreenWrapper>
  );
};

// ============================================================================
// UploadDocumentScreen
// ============================================================================
const UploadDocumentScreen = ({ onDocumentUpload }) => {
  const navigate = useNavigate();
  const [selectedFile, setSelectedFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [uploadMessage, setUploadMessage] = useState('');

  const handleFileChange = (event) => {
    if (event.target.files && event.target.files[0]) { setSelectedFile(event.target.files[0]); setUploadMessage(''); }
  };

  const handleUpload = () => {
    if (!selectedFile) { setUploadMessage('Please select a file to upload.'); return; }
    setUploading(true); setUploadMessage('Uploading...');
    setTimeout(() => {
      setUploading(false);
      setUploadMessage(`"${selectedFile.name}" uploaded successfully! Analyzing document...`);
      setTimeout(() => { if (onDocumentUpload) onDocumentUpload(selectedFile.name); navigate('/chat'); }, 2000);
    }, 3000);
  };

  return (
    <ScreenWrapper isCentered={true} maxWidthClass="max-w-xl">
      <h1 className="text-2xl sm:text-3xl md:text-4xl font-semibold text-gray-800 mb-6 text-center">Upload Policy Document</h1>
      <p className="text-base sm:text-lg text-gray-600 mb-8 text-center">Upload your existing policy document (PDF, DOCX) to get a tailored recommendation.</p>
      <div className="flex flex-col items-center justify-center p-6 bg-gray-50 border border-gray-200 rounded-xl shadow-inner w-full max-w-md">
        <input type="file" accept=".pdf,.doc,.docx" onChange={handleFileChange} className="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-cyan-600 file:text-white hover:file:bg-cyan-700 mb-4" aria-label="Upload policy document" />
        {selectedFile && <p className="text-gray-700 text-sm mb-4 text-center">Selected file: <span className="font-medium">{selectedFile.name}</span></p>}
        {uploadMessage && <p className={`text-sm mb-4 ${uploadMessage.includes('successfully') ? 'text-green-600' : 'text-red-600'}`}>{uploadMessage}</p>}
        <button onClick={handleUpload} disabled={!selectedFile || uploading} className={`font-bold py-3 px-8 rounded-xl shadow-lg transition duration-300 ease-in-out transform hover:scale-105 focus:outline-none focus:ring-4 ${selectedFile && !uploading ? 'bg-cyan-600 hover:bg-cyan-700 text-white focus:ring-cyan-300' : 'bg-gray-300 text-gray-500 cursor-not-allowed'}`} aria-label="Analyze document">
          {uploading ? 'Processing...' : 'Analyze Document'}
        </button>
      </div>
      <button onClick={() => navigate(-1)} className="mt-8 px-4 py-2 text-gray-600 border border-gray-300 rounded-lg hover:bg-gray-100 transition-colors duration-200 text-sm font-medium" aria-label="Back to plans">Back to Plans</button>
    </ScreenWrapper>
  );
};

// ============================================================================
// PolicyDetailScreen
// ============================================================================
const PolicyDetailScreen = ({ policy, comparisonFeedback, policiesToCompareCount, onTalkToAdvisor }) => {
  const navigate = useNavigate();
  useEffect(() => { window.scrollTo(0, 0); }, []);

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
            <ul className="list-disc list-inside text-gray-600 space-y-2 ml-4">{policy.mustHave.map((b, i) => <li key={i}>{b}</li>)}</ul>
          </div>
          <div className="bg-white p-5 rounded-xl shadow-md border border-gray-200">
            <h3 className="text-lg sm:text-xl font-semibold text-gray-800 mb-3 flex items-center">
              <svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6 text-red-500 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2m7-2a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>
              Good To Have Features
            </h3>
            <ul className="list-disc list-inside text-gray-600 space-y-2 ml-4">{policy.goodToHave.map((e, i) => <li key={i}>{e}</li>)}</ul>
          </div>
        </div>
        <div className="bg-white p-5 rounded-xl shadow-md border border-gray-200 mb-8">
          <h3 className="text-lg sm:text-xl font-semibold text-gray-800 mb-3 flex items-center">
            <svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6 text-purple-500 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" /></svg>
            Add On
          </h3>
          <ul className="list-disc list-inside text-gray-600 space-y-2 ml-4">{policy.addOns.map((c, i) => <li key={i}>{c}</li>)}</ul>
        </div>
        <div className="bg-white p-5 rounded-xl shadow-md border border-gray-200 mb-8">
          <h3 className="text-lg sm:text-xl font-semibold text-gray-800 mb-3 flex items-center">
            <svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6 text-green-500 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>
            Why Choose This Policy
          </h3>
          <p className="text-gray-600">This {policy.type?.toLowerCase()} insurance policy from {policy.company} offers comprehensive coverage with excellent customer satisfaction. With a rating of {policy.rating} out of 5 from {policy.reviewsCount?.toLocaleString()} reviews, it's a trusted choice.</p>
        </div>
        {comparisonFeedback && <p className="text-center text-sm mt-4 p-2 bg-yellow-100 text-yellow-800 rounded-md">{comparisonFeedback}</p>}
        <div className="text-center mt-8 space-y-4 flex flex-col sm:flex-row justify-center sm:space-y-0 sm:space-x-4">
          <button onClick={() => { if (onTalkToAdvisor) onTalkToAdvisor(policy); else navigate('/chat'); }} className="bg-cyan-600 hover:bg-cyan-700 text-white font-bold py-3 px-6 rounded-xl shadow-lg transition duration-300 ease-in-out transform hover:scale-105 focus:outline-none focus:ring-4 focus:ring-cyan-300" aria-label="Get unbiased advice">Get Unbiased Advice</button>
        </div>
      </div>
    </div>
  );
};

// ============================================================================
// PaymentScreen
// ============================================================================
const PaymentScreen = ({ policiesToCompare, onPaymentSuccess }) => {
  const navigate = useNavigate();
  const { user, updateUser } = useAuth();
  const [isProcessing, setIsProcessing] = useState(false);
  const pricingInfo = PAYMENT_PRICING.premium;

  const handlePaymentSubmit = async (e) => {
    e.preventDefault();
    setIsProcessing(true);
    try {
      const orderResponse = await apiRequestJSON('/api/payment/create-order', withJsonBody({ amount: pricingInfo.price * 100, currency: 'INR', user_id: user?.user?.id }));
      if (!orderResponse || !orderResponse.id) throw new Error('Failed to create order');
      const options = {
        key: orderResponse.key,
        amount: orderResponse.amount,
        currency: orderResponse.currency,
        name: 'Polysee Insurance',
        description: pricingInfo.description,
        order_id: orderResponse.id,
        handler: async function (response) {
          try {
            const verifyResponse = await apiRequestJSON('/api/payment/verify', withJsonBody({ razorpay_order_id: response.razorpay_order_id, razorpay_payment_id: response.razorpay_payment_id, razorpay_signature: response.razorpay_signature, user_id: user?.user?.id }));
            if (verifyResponse.status === 'success') {
              if (user && user.user) { updateUser({ ...user, user: { ...user.user, ...(verifyResponse.user || {}), is_premium: true }, is_premium: true }); }
              if (onPaymentSuccess) onPaymentSuccess();
              navigate('/chat');
            } else { alert(verifyResponse.message || "Payment verification failed"); }
          } catch (error) { console.error("Verification error:", error); alert("Payment verification failed. Please contact support."); }
        },
        prefill: { name: user?.user?.name, email: user?.user?.email, contact: user?.user?.phone },
        theme: { color: "#0891b2" },
        modal: { ondismiss: function () { setIsProcessing(false); } },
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
        <button onClick={() => navigate(-1)} className="p-2 mr-4 text-gray-600 hover:bg-gray-200 rounded-full transition-colors duration-200" aria-label="Go back">
          <svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" /></svg>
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
              {['30 days of unlimited policy comparisons', 'AI-powered policy recommendations', 'Expert policy advisor chat support', 'Detailed feature analysis & insights', 'Save and track your policy selections'].map((item, i) => (
                <li key={i} className="flex items-start">
                  <svg className="w-5 h-5 mr-2 mt-0.5 text-cyan-600 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" /></svg>
                  {item}
                </li>
              ))}
            </ul>
          </div>
          <div className="flex flex-wrap gap-2 mb-6">
            <div className="px-3 py-1.5 bg-green-100 text-green-800 rounded-full text-xs font-medium flex items-center"><svg className="w-3 h-3 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" /></svg>Secure Payment</div>
            <div className="px-3 py-1.5 bg-blue-100 text-blue-800 rounded-full text-xs font-medium flex items-center"><svg className="w-3 h-3 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" /></svg>Instant Access</div>
            <div className="px-3 py-1.5 bg-purple-100 text-purple-800 rounded-full text-xs font-medium flex items-center"><svg className="w-3 h-3 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>Money Back Guarantee</div>
          </div>
          <form onSubmit={handlePaymentSubmit}>
            <div className="flex flex-col sm:flex-row gap-3">
              <button type="submit" disabled={isProcessing} className={`flex-1 py-4 px-6 rounded-lg font-semibold text-lg transition-all duration-200 ${isProcessing ? 'bg-gray-400 text-white cursor-not-allowed' : 'bg-cyan-600 text-white hover:bg-cyan-700 hover:shadow-lg transform hover:-translate-y-0.5'}`}>
                {isProcessing ? (<span className="flex items-center justify-center"><svg className="animate-spin -ml-1 mr-3 h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path></svg>Processing...</span>) : `Pay ₹${pricingInfo.price}`}
              </button>
              <button type="button" onClick={() => navigate(-1)} disabled={isProcessing} className="sm:w-32 py-4 px-6 rounded-lg font-semibold border-2 border-gray-300 text-gray-700 hover:bg-gray-50 transition-colors duration-200 disabled:opacity-50 disabled:cursor-not-allowed">Cancel</button>
            </div>
          </form>
          <p className="text-xs text-gray-500 text-center mt-4">Payment is processed securely through Razorpay. You'll be redirected to complete the payment.</p>
        </div>
      </div>
    </div>
  );
};

// ============================================================================
// AppShell — wraps all routes; owns shared state (policies, chat, modals)
// ============================================================================
const AppShell = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { user, updateUser, isSubscribed, questionCount } = useAuth();

  // ─── API / policy data ────────────────────────────────────────────────────
  const [policiesData, setPoliciesData] = useState(fallbackPoliciesData);
  const [isLoadingPolicies, setIsLoadingPolicies] = useState(true);
  const [apiError, setApiError] = useState(null);

  // ─── Shared UI state (policies, chat context, modals) ────────────────────
  const [selectedPolicyType, setSelectedPolicyType] = useState(null);
  const [selectedPolicyId, setSelectedPolicyId] = useState(null);
  const [uploadedPolicyFileName, setUploadedPolicyFileName] = useState(null);
  const [policiesToCompare, setPoliciesToCompare] = useState([]);
  const [comparisonFeedback, setComparisonFeedback] = useState('');
  const [showMenuSidePanel, setShowMenuSidePanel] = useState(false);
  const [initialPolicyForChat, setInitialPolicyForChat] = useState(null);
  const [isDirectChatAccess, setIsDirectChatAccess] = useState(false);
  const [policyForAdvice, setPolicyForAdvice] = useState(null);
  const [showSingleComparison, setShowSingleComparison] = useState(false);
  const [expandedFeatureCategory, setExpandedFeatureCategory] = useState(null);
  const [showChatPolicyFeaturesDropdown, setShowChatPolicyFeaturesDropdown] = useState(false);
  const [showComparisonSidePanel, setShowComparisonSidePanel] = useState(false);
  const [showProfileModal, setShowProfileModal] = useState(false);
  const [showSubscriptionModal, setShowSubscriptionModal] = useState(false);
  const [floatingPolicy, setFloatingPolicy] = useState(null);
  const [showPaymentModal, setShowPaymentModal] = useState(false);
  const [showComparePaymentModal, setShowComparePaymentModal] = useState(false);
  const [hasSeenComparePaymentModal, setHasSeenComparePaymentModal] = useState(false);
  const [showChatHistorySidebar, setShowChatHistorySidebar] = useState(false);
  const [userSubscription, setUserSubscription] = useState('Free');
  const [lastComparedPolicies, setLastComparedPolicies] = useState(null);
  const [showFeedbackModal, setShowFeedbackModal] = useState(false);
  const feedbackShownForChats = useRef(new Set());
  const [feedbackToast, setFeedbackToast] = useState(false);
  const [prefillMessage, setPrefillMessage] = useState('');
  const [isChatSidebarOpen, setIsChatSidebarOpen] = useState(false);

  // ─── Current page helper (replaces currentScreen) ───────────────────────
  const currentPath = location.pathname;
  const isChatPage = currentPath === '/chat';
  const isHomePage = currentPath === '/';
  const isAboutPage = currentPath === '/about';
  const isPricingPage = currentPath === '/pricing';

  useEffect(() => {
    if (isChatPage) {
      setShowChatHistorySidebar(true);
    }
  }, [isChatPage]);

  // ─── Chat histories ───────────────────────────────────────────────────────
  const generateMessageId = () => `msg-${Date.now()}-${Math.random().toString(16).slice(2)}`;
  const clonePolicies = (policies = []) => policies.map(p => ({ ...p }));

  const determineSelectionType = (policies = [], uploadedDocName = null) => {
    const total = policies.length + (uploadedDocName ? 1 : 0);
    if (total >= 2) return 'COMPARISON';
    if (policies.length === 1) return 'SINGLE_POLICY';
    return 'GENERAL';
  };

  const createChatContext = (policiesForChat = [], uploadedDocName = null, initialPolicyId = null, overrides = {}) => {
    const cloned = clonePolicies(policiesForChat);
    return {
      selectionType: determineSelectionType(cloned, uploadedDocName),
      policies: cloned,
      uploadedDocName: uploadedDocName || null,
      initialPolicyId: initialPolicyId || (cloned[0]?.id ?? null),
      initialQuestion: overrides.initialQuestion ?? null,
      policyForAdviceId: overrides.policyForAdviceId ?? (initialPolicyId || (cloned[0]?.id ?? null)),
    };
  };

  const getInitialBotMessageText = (policyType, policiesForChat = [], uploadedDocName = null) => {
    if (policiesForChat.length >= 2) {
      const names = policiesForChat.map(p => `"${p.name}"`).join(', ');
      return `Hello! I see you're comparing ${names}. What would you like to know? Compare`;
    } else if (policiesForChat.length === 1) {
      return `Hello! I'm your Policy Advisor. You're viewing "${policiesForChat[0].name}". What would you like to know?`;
    }
    return policyType
      ? `Hello! I'm your Policy Advisor. I can help with ${policyType.toLowerCase()} insurance. What would you like to know?`
      : `Hello! I'm your Policy Advisor. I can help with insurance decisions. What are you interested in?`;
  };

  const buildTitleFromContext = (context, fallbackTitle = 'General Inquiry') => {
    if (!context) return fallbackTitle;
    const { selectionType, policies = [], uploadedDocName } = context;
    if (selectionType === 'SINGLE_POLICY' && policies.length > 0) return policies[0].name || fallbackTitle;
    if (selectionType === 'COMPARISON') {
      if (policies.length >= 2) {
        const base = `${policies[0].name} vs ${policies[1].name}`;
        const extra = policies.length + (uploadedDocName ? 1 : 0) - 2;
        return extra > 0 ? `${base} +${extra}` : base;
      }
      if (policies.length === 1 && uploadedDocName) return `${policies[0].name} vs ${uploadedDocName}`;
    }
    return fallbackTitle;
  };

  const findExistingThreadByContext = (targetContext, histories) => {
    if (!targetContext || !histories?.length) return null;
    const { selectionType, policies = [] } = targetContext;
    if (selectionType === 'GENERAL') return histories.find(c => c.context?.selectionType === 'GENERAL') || null;
    if (selectionType === 'SINGLE_POLICY' && policies.length > 0) {
      const tId = policies[0]?.id;
      return histories.find(c => c.context?.selectionType === 'SINGLE_POLICY' && c.context?.policies?.[0]?.id === tId) || null;
    }
    if (selectionType === 'COMPARISON' && policies.length >= 2) {
      const tIds = policies.map(p => p.id).sort();
      return histories.find(c => {
        if (c.context?.selectionType !== 'COMPARISON') return false;
        const cIds = (c.context?.policies || []).map(p => p.id).sort();
        return cIds.length === tIds.length && tIds.every((id, i) => id === cIds[i]);
      }) || null;
    }
    return null;
  };

  const applyChatContext = (context) => {
    if (!context) {
      setPoliciesToCompare([]); setComparisonFeedback(''); setInitialPolicyForChat(null);
      setUploadedPolicyFileName(null); setShowSingleComparison(false); setFloatingPolicy(null);
      setLastComparedPolicies(null); setShowComparisonSidePanel(false); setPolicyForAdvice(null);
      return;
    }
    const policiesClone = clonePolicies(context.policies || []);
    const advicePolicy = context.policyForAdviceId ? policiesClone.find(p => p.id === context.policyForAdviceId) : null;
    setPoliciesToCompare(policiesClone);
    setUploadedPolicyFileName(context.uploadedDocName || null);
    if (context.selectionType === 'SINGLE_POLICY') {
      const primary = advicePolicy || policiesClone[0] || null;
      setInitialPolicyForChat(primary); setComparisonFeedback(primary ? '1 policy selected.' : '');
      setShowSingleComparison(true); setFloatingPolicy(primary); setLastComparedPolicies(null);
      setShowComparisonSidePanel(false); setPolicyForAdvice(primary);
    } else if (context.selectionType === 'COMPARISON') {
      setInitialPolicyForChat(null);
      const total = policiesClone.length + (context.uploadedDocName ? 1 : 0);
      setShowSingleComparison(policiesClone.length === 1 && !!context.uploadedDocName);
      setComparisonFeedback(total > 0 ? `${total} ${total === 1 ? 'item' : 'items'} selected.` : '');
      setFloatingPolicy(null);
      if (policiesClone.length >= 2) { setLastComparedPolicies(policiesClone.map(p => ({ id: p.id, name: p.name }))); }
      else { setLastComparedPolicies(null); setShowComparisonSidePanel(false); }
      setPolicyForAdvice(null);
    } else {
      setInitialPolicyForChat(null); setComparisonFeedback(''); setShowSingleComparison(false);
      setFloatingPolicy(null); setLastComparedPolicies(null); setShowComparisonSidePanel(false); setPolicyForAdvice(null);
    }
  };

  const initialChatId = useRef('chat-initial-' + Date.now()).current;
  const [chatHistories, setChatHistories] = useState([{
    id: initialChatId,
    title: 'General Chat',
    messages: [{ id: generateMessageId(), text: getInitialBotMessageText(null), sender: 'bot' }],
    context: createChatContext(),
  }]);
  const [currentChatId, setCurrentChatId] = useState(initialChatId);

  // ─── Load policies ────────────────────────────────────────────────────────
  useEffect(() => {
    const loadPolicies = async () => {
      setIsLoadingPolicies(true); setApiError(null);
      try {
        const policies = await fetchPoliciesFromAPI();
        if (policies && policies.length > 0) {
          const transformed = policies.map(policy => {
            const mustHave = [], goodToHave = [], addOns = [];
            if (policy.claim_settlement_ratio) {
              const n = parseFloat(policy.claim_settlement_ratio.toString().replace('%', '').trim());
              mustHave.push(`Claim Settlement Ratio: ${!isNaN(n) ? `${n.toFixed(1)}%` : policy.claim_settlement_ratio}`);
            }
            if (policy.hospital_network) mustHave.push(`Hospital Network: ${policy.hospital_network.replace(/\s*hospitals?\s*$/i, '').trim()}`);
            if (policy.room_rent) mustHave.push(`Room Rent: ${policy.room_rent}`);
            if (policy.copayment) mustHave.push(`Copayment: ${policy.copayment}`);
            if (policy.restoration_benefit) mustHave.push(`Restoration Benefit: ${policy.restoration_benefit}`);
            if (policy.pre_post_hospitalization_coverage) mustHave.push(`Pre & Post Hospitalization: ${policy.pre_post_hospitalization_coverage}`);
            if (policy.waiting_period) goodToHave.push(`Waiting Period: ${policy.waiting_period}`);
            if (policy.no_claim_bonus) goodToHave.push(`No Claim Bonus: ${policy.no_claim_bonus}`);
            if (policy.disease_sub_limits) goodToHave.push(`Disease Sub-limits: ${policy.disease_sub_limits}`);
            if (policy.alternate_treatment_coverage) goodToHave.push(`AYUSH Treatment: ${policy.alternate_treatment_coverage}`);
            if (policy.maternity_care) goodToHave.push(`Maternity Care: ${policy.maternity_care}`);
            if (policy.newborn_care) goodToHave.push(`Newborn Care: ${policy.newborn_care}`);
            if (policy.health_checkups) goodToHave.push(`Health Checkups: ${policy.health_checkups}`);
            if (policy.domiciliary) addOns.push(`Domiciliary: ${policy.domiciliary}`);
            if (policy.outpatient_department) addOns.push(`OPD Coverage: ${policy.outpatient_department}`);
            if (policy.lifelong_renewal) addOns.push(`Lifelong Renewal: ${policy.lifelong_renewal}`);
            if (policy.critical_illness_rider) addOns.push(`Critical Illness Rider: ${policy.critical_illness_rider}`);
            if (policy.accident_disability_rider) addOns.push(`Accident & Disability Rider: ${policy.accident_disability_rider}`);
            return { ...policy, mustHave: mustHave.length > 0 ? mustHave : (policy.benefits || []), goodToHave: goodToHave.length > 0 ? goodToHave : (policy.exclusions || []), addOns: addOns.length > 0 ? addOns : (policy.eligibility || []) };
          });
          setPoliciesData(transformed);
        }
      } catch (error) { setApiError('Failed to connect to backend. Using sample data.'); }
      finally { setIsLoadingPolicies(false); }
    };
    loadPolicies();

    const handleOpenPaymentModal = () => setShowSubscriptionModal(true);
    const handleOpenProfileModal = () => setShowProfileModal(true);
    window.addEventListener('openPaymentModal', handleOpenPaymentModal);
    window.addEventListener('openProfileModal', handleOpenProfileModal);
    return () => {
      window.removeEventListener('openPaymentModal', handleOpenPaymentModal);
      window.removeEventListener('openProfileModal', handleOpenProfileModal);
    };
  }, []);

  // ─── Load user chat sessions ──────────────────────────────────────────────
  useEffect(() => {
    if (user?.user?.id) {
      apiRequestJSON(`/api/user/chats/${user.user.id}`)
        .then(data => {
          if (data.status === 'success' && data.sessions.length > 0) {
            const sessions = data.sessions.map(s => ({ id: s.id, title: s.title || 'New Chat', messages: s.messages, context: s.context || {}, timestamp: new Date(s.updated_at) }));
            setChatHistories(prev => { const newSessions = sessions.filter(s => !prev.find(p => p.id === s.id)); return [...newSessions, ...prev]; });
          }
        })
        .catch(err => console.error("Failed to fetch chats", err));
    }
  }, [user?.user?.id]);

  // ─── Save chat to backend ─────────────────────────────────────────────────
  const saveChatToBackend = async (chat) => {
    if (!user?.user?.id || chat.id?.startsWith('chat-initial-')) return;
    try {
      await apiRequestJSON('/api/user/chats', withJsonBody({ user_id: user.user.id, session_id: chat.id, title: chat.title, messages: chat.messages, context: chat.context }));
    } catch (err) { console.error("Failed to save chat", err); }
  };

  // ─── handleNewChat ────────────────────────────────────────────────────────
  const handleNewChat = (policiesForChat = [], uploadedDocName = null, options = {}) => {
    const { skipInitialMessage = false, initialPolicyId = null, customInitialQuestion = null, policyForAdviceId = null, policyTypeOverride = undefined } = options;
    const defaultPolicyId = policiesForChat[0]?.id ?? null;
    const effectiveInitialPolicyId = initialPolicyId ?? defaultPolicyId;
    const newContext = createChatContext(policiesForChat, uploadedDocName, effectiveInitialPolicyId, { initialQuestion: customInitialQuestion, policyForAdviceId: policyForAdviceId || effectiveInitialPolicyId });
    const existingThread = findExistingThreadByContext(newContext, chatHistories);
    if (existingThread) { setCurrentChatId(existingThread.id); applyChatContext(existingThread.context); return existingThread; }

    const newChatId = `chat-${Date.now()}`;
    const effectivePolicyType = policyTypeOverride !== undefined ? policyTypeOverride : selectedPolicyType;
    const initialBotText = getInitialBotMessageText(effectivePolicyType, policiesForChat, uploadedDocName);
    const initialMessages = (!skipInitialMessage && initialBotText) ? [{ id: generateMessageId(), text: initialBotText, sender: 'bot' }] : [];
    const newChatTitle = newContext.selectionType === 'GENERAL' ? 'General Chat' : buildTitleFromContext(newContext, 'New Chat');
    const newSession = { id: newChatId, title: newChatTitle, messages: initialMessages, context: newContext };
    setChatHistories(prev => [...prev, newSession]);
    setCurrentChatId(newChatId);
    applyChatContext(newContext);
    setShowChatHistorySidebar(false);
    return newSession;
  };

  // ─── handleNewMessage ─────────────────────────────────────────────────────
  const handleNewMessage = async (message, sender, options = {}) => {
    const { chatId: explicitChatId = null, chatContextOverride = null, chatSnapshot = null } = options;
    const targetChatId = explicitChatId || currentChatId;
    if (!targetChatId) return;
    if (sender === 'user' && !isSubscribed && questionCount >= 10) { setShowSubscriptionModal(true); return; }

    const userMessageId = generateMessageId();
    setChatHistories(prev => prev.map(chat => chat.id !== targetChatId ? chat : {
      ...chat,
      messages: [...chat.messages, { id: userMessageId, text: message, sender }],
      title: chat.title === 'New Chat' && sender === 'user' ? message.substring(0, 30) + (message.length > 30 ? '...' : '') : chat.title,
      context: sender === 'user' && !chat.context?.initialQuestion && !chat.messages.some(m => m.sender === 'user') ? { ...chat.context, initialQuestion: message } : chat.context,
    }));

    if (sender !== 'user') return;

    const thinkingMessageId = generateMessageId();
    setChatHistories(prev => prev.map(chat => chat.id !== targetChatId ? chat : { ...chat, messages: [...chat.messages, { id: thinkingMessageId, text: '...', sender: 'bot' }] }));

    try {
      const selectedPolicyIds = [];
      const targetChatState = chatSnapshot || chatHistories.find(c => c.id === targetChatId);
      const chatContext = chatContextOverride || targetChatState?.context || null;
      if (chatContext?.policies?.length > 0) selectedPolicyIds.push(...chatContext.policies.map(p => p.id));
      else if (policiesToCompare?.length > 0) selectedPolicyIds.push(...policiesToCompare.map(p => p.id));
      else if (policyForAdvice) selectedPolicyIds.push(policyForAdvice.id);

      const baseMessages = (targetChatState?.messages || []).filter(m => m.id !== thinkingMessageId);
      const chatHistory = [...baseMessages, { id: generateMessageId(), text: message, sender }].map(m => ({ role: m.sender, content: m.text }));

      const chatResponse = await chatWithAI(message, selectedPolicyIds, chatHistory, {}, user?.user?.id);

      setChatHistories(prev => prev.map(chat => chat.id !== targetChatId ? chat : {
        ...chat,
        messages: chat.messages.map(msg => msg.id !== thinkingMessageId ? msg : {
          ...msg, text: chatResponse.response, followUpQuestions: chatResponse.followUpQuestions,
          intent: chatResponse.intent, comparisonType: chatResponse.comparisonType,
          individualAnswers: chatResponse.individualAnswers, isClarification: chatResponse.isClarification || false,
          suggestedQuestions: chatResponse.suggestedQuestions || [],
        }),
      }));

      const updatedBotMessage = { id: thinkingMessageId, text: chatResponse.response, followUpQuestions: chatResponse.followUpQuestions, sender: 'bot', intent: chatResponse.intent, comparisonType: chatResponse.comparisonType, individualAnswers: chatResponse.individualAnswers };
      const newTitle = (targetChatState?.title === 'New Chat') ? message.substring(0, 30) + (message.length > 30 ? '...' : '') : targetChatState?.title || 'New Chat';
      saveChatToBackend({ id: targetChatId, title: newTitle, messages: [...baseMessages, { id: userMessageId, text: message, sender: 'user' }, updatedBotMessage], context: targetChatState?.context });

      if (chatResponse.intent === 'COMPARISON' && selectedPolicyIds.length >= 2) {
        const compared = selectedPolicyIds.map(id => policiesToCompare?.find(p => p.id === id) || chatContext?.policies?.find(p => p.id === id) || policiesData.find(p => p.id === id)).filter(Boolean).map(p => ({ id: p.id, name: p.name }));
        if (compared.length >= 2) setLastComparedPolicies(compared);
      }
      if (chatResponse.openPolicyFeatures) setShowChatPolicyFeaturesDropdown(true);
    } catch (error) {
      console.error('Error getting Chat API response:', error);
      if (error.status === 402) {
        setShowPaymentModal(true);
        setChatHistories(prev => prev.map(chat => chat.id !== targetChatId ? chat : { ...chat, messages: chat.messages.map(msg => msg.id !== thinkingMessageId ? msg : { ...msg, text: 'You have reached your free limit. Please upgrade to continue.', isError: true }) }));
        return;
      }
      setChatHistories(prev => prev.map(chat => chat.id !== targetChatId ? chat : { ...chat, messages: chat.messages.map(msg => msg.id !== thinkingMessageId ? msg : { ...msg, text: 'Sorry, I encountered an error. Please try again.' }) }));
    }
  };

  // ─── Navigation helpers ───────────────────────────────────────────────────
  const handleCheckMyPolicyFromHome = () => {
    setSelectedPolicyType(null); setPoliciesToCompare([]); setComparisonFeedback('');
    setPolicyForAdvice(null); setShowSingleComparison(false); setFloatingPolicy(null);
    navigate('/chat');
    setTimeout(() => handleNewChat(), 0);
  };

  const handleExplorePolicyTypesFromHome = () => {
    setSelectedPolicyType(null); setPoliciesToCompare([]); setComparisonFeedback('');
    navigate('/policies');
  };

  const handleGetAdvice = (policy) => {
    if (!isSubscribed) { setShowSubscriptionModal(true); return; }
    if (policyForAdvice?.id === policy.id) {
      setPolicyForAdvice(null); setFloatingPolicy(null);
      handleNewChat([], null, { skipInitialMessage: false });
      navigate('/chat');
    } else {
      setShowMenuSidePanel(false); setPolicyForAdvice(policy);
      handleNewChat([policy], null, { skipInitialMessage: true, initialPolicyId: policy.id });
      setFloatingPolicy(policy);
      navigate('/chat');
    }
  };

  const handlePolicyNameClick = (policy) => {
    setShowMenuSidePanel(false);
    handleNewChat([policy], null, { skipInitialMessage: true, initialPolicyId: policy.id, policyForAdviceId: policy.id });
    navigate('/chat');
  };

  const handleCompareClick = (policyObjectToCompare) => {
    if (policyForAdvice?.id === policyObjectToCompare.id) setPolicyForAdvice(null);
    const isSelected = policiesToCompare.some(p => p.id === policyObjectToCompare.id);
    let updated;
    if (isSelected) {
      updated = policiesToCompare.filter(p => p.id !== policyObjectToCompare.id);
      setComparisonFeedback(updated.length > 0 ? `${updated.length} ${updated.length === 1 ? 'policy' : 'policies'} selected.` : '');
    } else {
      if (policiesToCompare.length >= 5) { setComparisonFeedback("Max 5 policies. Deselect one to add another."); return; }
      updated = [...policiesToCompare, policyObjectToCompare];
      setComparisonFeedback(`${updated.length} ${updated.length === 1 ? 'policy' : 'policies'} selected.`);
    }
    setPoliciesToCompare(updated);
    if (updated.length >= 2) setLastComparedPolicies(updated.map(p => ({ id: p.id, name: p.name })));
    else setLastComparedPolicies(null);
  };

  const handleClearComparison = () => {
    setPoliciesToCompare([]); setComparisonFeedback(''); setPolicyForAdvice(null);
    setShowSingleComparison(false); setFloatingPolicy(null); setLastComparedPolicies(null); setUploadedPolicyFileName(null);
    handleNewChat([], null, { policyTypeOverride: null });
    navigate('/chat');
  };

  const handleChatWithPoliciesContext = (policies, uploadedDocName = null, customMessage = null) => {
    if (policies.length >= 1 && !isSubscribed) { setShowSubscriptionModal(true); return; }
    setShowMenuSidePanel(false);
    handleNewChat(policies, uploadedDocName);
    navigate('/chat');
    setPrefillMessage('');
  };

  const handleDocumentUploadSuccess = (fileName) => {
    setUploadedPolicyFileName(fileName);
    handleNewChat([], fileName);
    navigate('/chat');
  };

  const handleFeatureClick = (feature) => {
    let message = '';
    if (policiesToCompare?.length >= 2) message = `Can you compare the ${feature.toLowerCase()}?`;
    else if (policiesToCompare?.length === 1) { setInitialPolicyForChat(policiesToCompare[0]); message = `Can you tell me more about ${feature} in this policy?`; }
    else message = `Can you tell me more about ${feature}?`;
    if (!isChatPage) navigate('/chat');
    handleNewMessage(message, 'user');
  };

  const handleDesktopFeatureClick = (feature) => {
    setShowChatPolicyFeaturesDropdown(false);
    if (!isChatPage) navigate('/chat');
    handleNewMessage(`Can you tell me more about ${feature} in this policy?`, 'user');
  };

  const handleBackToHome = () => {
    if (isChatPage && !feedbackShownForChats.current.has(currentChatId)) {
      feedbackShownForChats.current.add(currentChatId);
      setShowFeedbackModal(true);
      return;
    }
    navigate('/');
  };

  const handleFeedbackSubmit = (rating, feedbackText) => {
    setShowFeedbackModal(false);
    console.log('Feedback:', { chatId: currentChatId, rating, feedbackText });
    setFeedbackToast(true);
    setTimeout(() => setFeedbackToast(false), 3000);
    navigate('/');
  };

  const handleFeedbackSkip = () => { setShowFeedbackModal(false); navigate('/'); };

  const handleMenuClick = () => {
    if (!showMenuSidePanel) { setShowChatHistorySidebar(false); setShowComparisonSidePanel(false); setShowSingleComparison(false); setExpandedFeatureCategory(null); setShowChatPolicyFeaturesDropdown(false); }
    setShowMenuSidePanel(prev => !prev);
  };

  const handleSelectChat = (chatId) => {
    const selected = chatHistories.find(c => c.id === chatId) || null;
    setCurrentChatId(chatId);
    applyChatContext(selected?.context ?? null);
    setShowMenuSidePanel(false); setShowChatHistorySidebar(false);
    if (!isChatPage) navigate('/chat');
  };

  const handleToggleChatHistorySidebar = () => {
    if (!showChatHistorySidebar) { setShowMenuSidePanel(false); setShowComparisonSidePanel(false); setShowSingleComparison(false); setExpandedFeatureCategory(null); setShowChatPolicyFeaturesDropdown(false); }
    setShowChatHistorySidebar(prev => !prev);
  };

  const handleOpenGeneralChat = () => {
    setPoliciesToCompare([]); setPolicyForAdvice(null); setUploadedPolicyFileName(null);
    handleNewChat([], null, { skipInitialMessage: false });
    setShowChatHistorySidebar(false);
    if (!isChatPage) navigate('/chat');
  };

  const handleDeleteChat = async (chatId) => {
    setChatHistories(prev => prev.filter(c => c.id !== chatId));
    if (currentChatId === chatId) {
      const remaining = chatHistories.filter(c => c.id !== chatId);
      if (remaining.length > 0) { setCurrentChatId(remaining[0].id); applyChatContext(remaining[0].context); }
      else handleNewChat([], null, { skipInitialMessage: false });
    }
    if (user?.user?.id) {
      try { await fetch(`${API_BASE_URL}/user/chats/${user.user.id}/${chatId}`, { method: 'DELETE' }); }
      catch (e) { console.error('Failed to delete chat:', e); }
    }
  };

  const handleClearAllChats = async () => {
    setChatHistories([]);
    handleNewChat([], null, { skipInitialMessage: false });
    if (user?.user?.id) {
      try { await fetch(`${API_BASE_URL}/user/chats/${user.user.id}`, { method: 'DELETE' }); }
      catch (e) { console.error('Failed to clear chats:', e); }
    }
  };

  const handleUpdateProfile = async (data) => {
    try {
      const response = await apiRequestJSON('/api/user/profile', withJsonBody({ user_id: user?.user?.id, ...data }));
      if (response.status === 'success') updateUser({ ...user, user: response.user });
    } catch (error) { console.error("Failed to update profile:", error); alert("Failed to update profile."); }
  };

  const handleChatPolicyFeaturesClick = () => {
    if (!showChatPolicyFeaturesDropdown) { setShowChatHistorySidebar(false); setShowMenuSidePanel(false); setShowComparisonSidePanel(false); setShowSingleComparison(false); setExpandedFeatureCategory(null); }
    setShowChatPolicyFeaturesDropdown(prev => !prev);
  };

  const handleMobilePolicyFeaturesClick = () => {
    if (!showChatPolicyFeaturesDropdown) { setShowChatHistorySidebar(false); setShowMenuSidePanel(false); setShowComparisonSidePanel(false); setShowSingleComparison(false); setExpandedFeatureCategory(null); }
    setShowChatPolicyFeaturesDropdown(prev => !prev);
  };

  const handleComparePaymentOptionSelected = (option) => {
    setShowComparePaymentModal(false);
    if (option === 'free') setShowSingleComparison(true);
    else if (option === 'subscription') navigate('/payment');
  };

  const handleCloseClick = () => {
    setShowMenuSidePanel(false); setExpandedFeatureCategory(null); setShowSingleComparison(false);
    setShowComparisonSidePanel(false); setShowChatPolicyFeaturesDropdown(false);
    setShowPaymentModal(false); setShowComparePaymentModal(false); setShowChatHistorySidebar(false);
  };

  const showBackButton = !['/'].includes(currentPath);
  const showCloseButton = isChatPage && (expandedFeatureCategory || showSingleComparison || showComparisonSidePanel || showPaymentModal || showComparePaymentModal);

  const currentPolicy = selectedPolicyId ? policiesData.find(p => p.id === selectedPolicyId) : null;
  const currentChatData = chatHistories.find(c => c.id === currentChatId);

  // ─── TopBar back handler ──────────────────────────────────────────────────
  const handleBackClick = () => {
    if (showFeedbackModal) { setShowFeedbackModal(false); navigate('/'); return; }
    if (showSubscriptionModal) { setShowSubscriptionModal(false); return; }
    if (showProfileModal) { setShowProfileModal(false); return; }
    if (showPaymentModal) { setShowPaymentModal(false); return; }
    if (showComparePaymentModal) { setShowComparePaymentModal(false); return; }
    if (isChatPage) {
      if (showChatHistorySidebar) { setShowChatHistorySidebar(false); return; }
      if (showMenuSidePanel) { setShowMenuSidePanel(false); return; }
      if (showComparisonSidePanel) { setShowComparisonSidePanel(false); return; }
      if (showSingleComparison) { setShowSingleComparison(false); return; }
      if (expandedFeatureCategory) { setExpandedFeatureCategory(null); return; }
      if (showChatPolicyFeaturesDropdown) { setShowChatPolicyFeaturesDropdown(false); return; }
    }
    if (isChatPage && !feedbackShownForChats.current.has(currentChatId)) {
      feedbackShownForChats.current.add(currentChatId);
      setShowFeedbackModal(true);
      return;
    }
    navigate(-1);
  };

  // ─── Title for TopBar ─────────────────────────────────────────────────────
  const getPageTitle = () => {
    switch (currentPath) {
      case '/': return '';
      case '/chat': return '';
      case '/policies': return selectedPolicyType ? `${selectedPolicyType} Plans` : 'All Recommended Plans';
      case '/policy-details': return 'Policy Details';
      case '/upload': return 'Upload Policy Document';
      case '/payment': return 'Payment';
      case '/about': return 'About Us';
      case '/pricing': return 'Pricing';
      case '/prompt-editor': return 'Prompt Editor';
      case '/login': return 'Log In';
      case '/signup': return 'Sign Up';
      default: return '';
    }
  };

  return (
    <div className={`bg-white flex flex-col items-center font-inter text-gray-800 ${isChatPage ? 'h-full overflow-hidden' : 'min-h-full'}`}>
      {/* Loading / Error notifications */}
      {isLoadingPolicies && <LoadingSpinner message="Loading policies..." className="fixed top-4 right-4 bg-blue-500 text-white px-6 py-3 rounded-lg shadow-lg z-50" />}
      {apiError && <div className="fixed top-4 right-4 bg-yellow-500 text-white px-6 py-3 rounded-lg shadow-lg z-50">{apiError}</div>}

      <script src="https://cdn.tailwindcss.com"></script>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
        html, body { width: 100%; overflow-x: hidden; }
        body { font-family: 'Inter', sans-serif; }
        .thin-scrollbar::-webkit-scrollbar { width: 6px; }
        .thin-scrollbar::-webkit-scrollbar-track { background: rgba(15,23,42,0.3); }
        .thin-scrollbar::-webkit-scrollbar-thumb { background: rgba(148,163,184,0.3); border-radius: 3px; }
        .hide-horizontal-scrollbar { -ms-overflow-style: none; scrollbar-width: none; }
        .hide-horizontal-scrollbar::-webkit-scrollbar { display: none; }
        @keyframes fade-out { 0%,70% { opacity:1; } 100% { opacity:0; } }
        .animate-fade-out { animation: fade-out 3s ease-in-out forwards; }
        @keyframes blob { 0%,100% { transform:translate(0,0) scale(1); } 25% { transform:translate(20px,-50px) scale(1.1); } 50% { transform:translate(-20px,20px) scale(0.9); } 75% { transform:translate(50px,50px) scale(1.05); } }
        .animate-blob { animation: blob 20s infinite; }
        .animation-delay-2000 { animation-delay: 2s; }
        .animation-delay-4000 { animation-delay: 4s; }
        @keyframes accordion-down { from { height:0; opacity:0; } to { height:var(--radix-accordion-content-height); opacity:1; } }
        @keyframes accordion-up { from { height:var(--radix-accordion-content-height); opacity:1; } to { height:0; opacity:0; } }
        .animate-accordion-down { animation: accordion-down 0.2s ease-out; }
        .animate-accordion-up { animation: accordion-up 0.2s ease-out; }
        @keyframes marquee { 0% { transform:translateX(0%); } 100% { transform:translateX(-50%); } }
        .animate-marquee { animation-name: marquee; animation-timing-function: linear; animation-iteration-count: infinite; animation-duration: 30s; }
        .group:hover .animate-marquee { animation-play-state: paused !important; }
        .gemini-response h3 { font-size:1.1rem; font-weight:600; margin-top:1rem; margin-bottom:0.75rem; color:#1f2937; }
        .gemini-response p { margin-bottom:1rem; line-height:1.6; }
        .comparison-synthesis p { margin-bottom:0.75rem; }
        .comparison-synthesis ul,.comparison-synthesis ol { margin-left:1.25rem; margin-bottom:0.75rem; }
        .comparison-synthesis strong { font-weight:600; color:#1f2937; }
      `}</style>

      {/* TopBar */}
      <TopBar
        showBackButton={showBackButton}
        onBackClick={handleBackClick}
        title={getPageTitle()}
        showAuthButtons={isHomePage}
        onLoginClick={() => navigate('/login')}
        onSignUpClick={() => navigate('/signup')}
        isChatScreen={isChatPage}
        onToggleChatSidebar={() => setIsChatSidebarOpen(prev => !prev)}
        onMenuClick={handleMenuClick}
        isDirectChatAccess={isDirectChatAccess}
        onFeatureIconClick={isChatPage ? (f) => setExpandedFeatureCategory(f) : undefined}
        showCloseButton={showCloseButton}
        onCloseClick={handleCloseClick}
        isMenuSidePanelOpen={showMenuSidePanel}
        showPolicyFeaturesDropdown={showChatPolicyFeaturesDropdown}
        setShowPolicyFeaturesDropdown={setShowChatPolicyFeaturesDropdown}
        onDesktopFeatureClick={handleDesktopFeatureClick}
        onChatPolicyFeaturesClick={handleChatPolicyFeaturesClick}
        onToggleChatHistorySidebar={handleToggleChatHistorySidebar}
        onMobilePolicyFeaturesClick={isChatPage ? handleMobilePolicyFeaturesClick : undefined}
        onAboutUsClick={() => navigate('/about')}
        onHomeClick={handleBackToHome}
        onPricingClick={() => navigate('/pricing')}
        isAboutUsPage={isAboutPage}
        isPricingPage={isPricingPage}
        onFaqClick={isHomePage ? () => { document.getElementById('faq-section')?.scrollIntoView({ behavior: 'smooth' }); } : undefined}
        isHomePage={isHomePage}
        onLogout={handleBackToHome}
        onLoginSuccess={handleCheckMyPolicyFromHome}
      />

      {/* Page content */}
      <div className={`flex-grow w-full ${isChatPage ? 'mt-12' : 'mt-14 sm:mt-16'} flex flex-col ${
        isChatPage && isChatSidebarOpen ? 'ml-0 sm:ml-64' : ''
      } ${
        !isChatPage ? 'p-2 sm:p-4 md:p-6 lg:p-8' : 'h-[calc(100dvh-3rem)] sm:h-[calc(100vh-3rem)] max-h-[calc(100dvh-3rem)] sm:max-h-[calc(100vh-3rem)] overflow-hidden'
      }`}>
        <Routes>
          {/* Home */}
          <Route path="/" element={
            <HomeScreen
              onCheckMyPolicyClick={handleCheckMyPolicyFromHome}
              onExplorePolicyTypesClick={handleExplorePolicyTypesFromHome}
            />
          } />

          {/* Chat */}
          <Route path="/chat" element={
            <div className="flex h-full w-full">
              <PolicyAdvisorChat
                messages={currentChatData?.messages || []}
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
                onUploadDocument={() => navigate('/upload')}
                comparisonFeedback={comparisonFeedback}
                showMenuSidePanel={showMenuSidePanel}
                setShowMenuSidePanel={setShowMenuSidePanel}
                onPaymentScreenClick={() => navigate('/payment')}
                showSingleComparison={showSingleComparison}
                setShowSingleComparison={setShowSingleComparison}
                showComparisonSidePanel={showComparisonSidePanel}
                setShowComparisonSidePanel={setShowComparisonSidePanel}
                onFeatureClick={handleFeatureClick}
                expandedFeatureCategory={expandedFeatureCategory}
                setExpandedFeatureCategory={setExpandedFeatureCategory}
                policiesData={policiesData}
                showChatPolicyFeaturesDropdown={showChatPolicyFeaturesDropdown}
                setShowChatPolicyFeaturesDropdown={setShowChatPolicyFeaturesDropdown}
                floatingPolicy={floatingPolicy}
                onFloatingPolicyClick={handlePolicyNameClick}
                showPaymentModal={showPaymentModal}
                setShowPaymentModal={setShowPaymentModal}
                setPoliciesToCompare={setPoliciesToCompare}
                showComparePaymentModal={showComparePaymentModal}
                setShowComparePaymentModal={setShowComparePaymentModal}
                onComparePaymentOptionSelected={handleComparePaymentOptionSelected}
                hasSeenComparePaymentModal={hasSeenComparePaymentModal}
                setHasSeenComparePaymentModal={setHasSeenComparePaymentModal}
                showChatHistorySidebar={showChatHistorySidebar}
                setShowChatHistorySidebar={setShowChatHistorySidebar}
                chatHistories={chatHistories}
                currentChatId={currentChatId}
                onSelectChat={handleSelectChat}
                userSubscription={userSubscription}
                onChatWithPolicies={handleChatWithPoliciesContext}
                onStartNewChat={(policiesForNewChat = []) => {
                  handleNewChat(policiesForNewChat.length > 0 ? policiesForNewChat : [], uploadedPolicyFileName, { skipInitialMessage: false });
                  navigate('/chat');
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
          } />

          {/* Policies */}
          <Route path="/policies" element={
            <PolicyListingScreen
              onBack={() => navigate(-1)}
              onGetAdvice={handleGetAdvice}
              policyType={selectedPolicyType}
              onSelectPolicyType={setSelectedPolicyType}
              showCancelButton={false}
              onCancel={() => navigate('/chat')}
              onUploadDocument={() => navigate('/upload')}
              onCompareClick={handleCompareClick}
              comparisonFeedback={comparisonFeedback}
              policiesToCompare={policiesToCompare}
              onClearComparison={handleClearComparison}
              onInitiateSelectedComparison={(policies) => {
                handleNewChat(policies, uploadedPolicyFileName, { skipInitialMessage: false });
                navigate('/chat');
              }}
              policiesData={policiesData}
            />
          } />

          {/* Policy Detail */}
          <Route path="/policy-details" element={
            <PolicyDetailScreen
              policy={currentPolicy}
              comparisonFeedback={comparisonFeedback}
              policiesToCompareCount={policiesToCompare.length}
              onTalkToAdvisor={(p) => handleChatWithPoliciesContext([p])}
            />
          } />

          {/* Upload */}
          <Route path="/upload" element={
            <UploadDocumentScreen onDocumentUpload={handleDocumentUploadSuccess} />
          } />

          {/* Payment Info */}
          <Route path="/payment-info" element={
            <PaymentInfo onUpgrade={() => navigate('/payment')} onBack={() => navigate(-1)} />
          } />

          {/* Payment */}
          <Route path="/payment" element={
            <PaymentScreen
              policiesToCompare={policiesToCompare}
              onPaymentSuccess={() => {
                handleNewMessage("Payment successful! You now have premium access. How would you like to proceed?", 'bot');
                navigate('/chat');
              }}
            />
          } />

          {/* Login */}
          <Route path="/login" element={<LoginScreen />} />

          {/* Sign Up */}
          <Route path="/signup" element={<SignUpScreen />} />

          {/* About */}
          <Route path="/about" element={<AboutUs onBack={() => navigate(-1)} />} />

          {/* Pricing */}
          <Route path="/pricing" element={
            <PricingPage onBack={() => navigate(-1)} onUpgrade={() => setShowSubscriptionModal(true)} />
          } />

          {/* Prompt Editor */}
          <Route path="/prompt-editor" element={
            <PromptEditor onBack={() => navigate(-1)} user={user} />
          } />

          {/* Fallback */}
          <Route path="*" element={
            <HomeScreen
              onCheckMyPolicyClick={handleCheckMyPolicyFromHome}
              onExplorePolicyTypesClick={handleExplorePolicyTypesFromHome}
            />
          } />
        </Routes>
      </div>

      {/* Global Modals */}
      <UserProfileModal isOpen={showProfileModal} onClose={() => setShowProfileModal(false)} user={user?.user} onUpdateProfile={handleUpdateProfile} />
      <SubscriptionModal isOpen={showSubscriptionModal} onClose={() => setShowSubscriptionModal(false)} user={user} />
      <FeedbackModal isOpen={showFeedbackModal} onSubmit={handleFeedbackSubmit} onSkip={handleFeedbackSkip} />

      {feedbackToast && (
        <div className="fixed top-6 left-1/2 -translate-x-1/2 z-[60] animate-fade-out">
          <div className="bg-green-600 text-white px-6 py-3 rounded-xl shadow-lg text-sm font-medium">Thank you for your feedback!</div>
        </div>
      )}
    </div>
  );
};

// ============================================================================
// App — root entry point wrapping everything in BrowserRouter
// ============================================================================
const App = () => (
  <BrowserRouter>
    <AppShell />
  </BrowserRouter>
);

export default App;