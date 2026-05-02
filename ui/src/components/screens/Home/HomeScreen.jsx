import React, { useState } from 'react';
import { motion, useInView } from 'framer-motion';
import { Lightbulb, Building2, Shield, Zap, Award, Heart, CheckCircle, XCircle, Sparkles, MessageSquare, Star, Send } from 'lucide-react';
import Button from '../../common/Button';
import Modal from '../../common/Modal';

const HomeScreen = ({ onCheckMyPolicyClick, onExplorePolicyTypesClick }) => {
  // Fixed developer video URL
  const developerVideoUrl = "https://sample-videos.com/video123/mp4/720/big_buck_bunny_720p_1mb.mp4";
  
  // State for OTP modal
  const [showOtpModal, setShowOtpModal] = useState(false);
  const [mobileNumber, setMobileNumber] = useState('');

  // State for feedback section
  const [feedbackText, setFeedbackText] = useState('');
  const [feedbackRating, setFeedbackRating] = useState(0);
  const [hoveredRating, setHoveredRating] = useState(0);
  const [feedbackSubmitted, setFeedbackSubmitted] = useState(false);
  const [feedbackSubmitting, setFeedbackSubmitting] = useState(false);
  
  // Handle button click
  const handleButtonClick = () => {
    setShowOtpModal(true);
  };
  
  // Handle sending OTP - MODIFIED: Directly navigate to chatbot
  const handleSendOtp = (e) => {
    e.preventDefault();
    // In a real app, you would send the OTP to the mobile number
    console.log(`Sending OTP to ${mobileNumber}`);
    // Close modal and navigate to chatbot screen
    setShowOtpModal(false);
    setMobileNumber('');
    onCheckMyPolicyClick();
  };
  
  // Close modal
  const closeModal = () => {
    setShowOtpModal(false);
    setMobileNumber('');
  };

  // Handle feedback submission
  const handleFeedbackSubmit = async (e) => {
    e.preventDefault();
    if (!feedbackText.trim()) return;

    setFeedbackSubmitting(true);
    try {
      const response = await fetch('/api/feedback', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          user_id: localStorage.getItem('userId') || null,
          feedback_text: feedbackText,
          rating: feedbackRating > 0 ? feedbackRating : null,
        }),
      });

      if (response.ok) {
        setFeedbackSubmitted(true);
        setFeedbackText('');
        setFeedbackRating(0);
        // Reset after 5 seconds
        setTimeout(() => setFeedbackSubmitted(false), 5000);
      } else {
        console.error('Failed to submit feedback');
      }
    } catch (error) {
      console.error('Error submitting feedback:', error);
    } finally {
      setFeedbackSubmitting(false);
    }
  };

  const containerVariants = {
    hidden: { opacity: 0 },
    visible: {
      opacity: 1,
      transition: {
        staggerChildren: 0.2,
        delayChildren: 0.1,
      }
    }
  };

  const itemVariants = {
    hidden: { opacity: 0, y: 20 },
    visible: {
      opacity: 1,
      y: 0,
      transition: { duration: 0.6, ease: 'easeOut' }
    }
  };

  const featureBoxVariants = {
    hidden: { opacity: 0, y: 30, scale: 0.95 },
    visible: {
      opacity: 1,
      y: 0,
      scale: 1,
      transition: {
        type: 'spring',
        stiffness: 300,
        damping: 25,
        duration: 0.5
      }
    }
  };

  const comparisonItemVariants = {
    hidden: { opacity: 0, x: -20 },
    visible: (i) => ({
      opacity: 1,
      x: 0,
      transition: {
        delay: i * 0.1,
        duration: 0.4,
        ease: 'easeOut'
      }
    })
  };

  const benefitCardVariants = {
    hidden: { opacity: 0, y: 20, scale: 0.9 },
    visible: (i) => ({
      opacity: 1,
      y: 0,
      scale: 1,
      transition: {
        delay: i * 0.15,
        type: 'spring',
        stiffness: 300,
        damping: 20
      }
    })
  };

  return (
    <div className="flex flex-col min-h-screen bg-white w-full">
      {/* Hero Section */}
      <motion.section
        initial="hidden"
        animate="visible"
        variants={containerVariants}
        className="w-full bg-gradient-to-br from-white via-cyan-50/20 to-blue-50/30 shadow-md py-12 mb-0"
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 md:px-8">
          <div className="flex flex-col md:flex-row items-center justify-between gap-12">
            {/* Left Column - Text Content */}
            <motion.div variants={itemVariants} className="md:w-1/2">
              <div className="text-center md:text-left">
                <motion.h1
                  className="text-4xl sm:text-5xl md:text-6xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-gray-900 via-cyan-800 to-blue-900 leading-tight mb-6"
                  variants={itemVariants}
                >
                  <span className="block">Get Unbiased, Instant Answers</span>
                  <span className="block">to Any Policy Question</span>
                </motion.h1>
                <motion.p
                  variants={itemVariants}
                  className="text-xl text-gray-600 mb-10"
                >
                  AI-powered, unbiased insurance policy analysis
                </motion.p>

                <motion.button
                  variants={itemVariants}
                  whileHover={{ scale: 1.05, y: -4 }}
                  whileTap={{ scale: 0.98 }}
                  onClick={handleButtonClick}
                  className="bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-700 hover:to-blue-700 text-white font-bold py-4 px-8 rounded-xl shadow-lg w-full max-w-xs mb-4 mx-auto md:mx-0 transition-all duration-300"
                >
                  Start Analyzing My Policy
                </motion.button>
              </div>
              
              <motion.div
                variants={containerVariants}
                className="flex flex-col sm:flex-row justify-center md:justify-start items-center gap-8 mt-8"
              >
                <motion.div
                  variants={itemVariants}
                  whileHover={{ scale: 1.05, y: -5 }}
                  className="flex flex-col items-center"
                >
                  <div className="w-20 h-20 rounded-full bg-gradient-to-br from-cyan-500 to-blue-600 flex items-center justify-center mb-4 shadow-lg">
                    <Lightbulb className="h-10 w-10 text-white" />
                  </div>
                  <p className="text-lg font-semibold text-gray-800 text-center">Backed by AI, not commissions</p>
                </motion.div>

                <motion.div
                  variants={itemVariants}
                  whileHover={{ scale: 1.05, y: -5 }}
                  className="flex flex-col items-center"
                >
                  <div className="w-20 h-20 rounded-full bg-gradient-to-br from-purple-500 to-pink-600 flex items-center justify-center mb-4 shadow-lg">
                    <Building2 className="h-10 w-10 text-white" />
                  </div>
                  <p className="text-lg font-semibold text-gray-800 text-center">Covers 50+ insurers in India</p>
                </motion.div>
              </motion.div>
            </motion.div>
            {/* Right Column - Illustration */}
            <motion.div
              variants={itemVariants}
              whileHover={{ scale: 1.05, rotate: 2 }}
              transition={{ type: "spring", stiffness: 300 }}
              className="w-full md:w-1/2 flex justify-center mt-8"
            >
              <div className="relative">
                <div className="absolute inset-0 bg-gradient-to-br from-cyan-200/30 to-blue-200/30 rounded-full blur-3xl"></div>
                <img
                  src="https://z-cdn-media.chatglm.cn/files/d4105b58-08a3-4bb8-b8f1-a3fe58c62593_pasted_image_1759210573710.jpg?auth_key=1790746581-6af68fe511a94e3b844fafe88b2f6605-0-c2511a8f3ad4d1143a1ce462975acc61"
                  alt="Policy analysis with security shield"
                  className="w-64 h-64 sm:w-80 sm:h-80 md:w-[32rem] md:h-[32rem] object-contain relative z-10"
                  style={{
                    mixBlendMode: 'multiply',
                    filter: 'brightness(1.1) contrast(1.1)'
                  }}
                />
              </div>
            </motion.div>
          </div>
        </div>
      </motion.section>

      {/* OTP Login Modal - SIMPLIFIED: Only phone number input */}
      <Modal isOpen={showOtpModal} onClose={closeModal} size="sm" contentClassName="p-8">
        <div className="text-center mb-6">
          <div className="mx-auto bg-cyan-100 w-16 h-16 rounded-full flex items-center justify-center mb-4">
            <svg xmlns="http://www.w3.org/2000/svg" className="h-8 w-8 text-cyan-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
            </svg>
          </div>
          <h2 className="text-2xl font-bold text-gray-800">Enter Your Mobile Number</h2>
          <p className="text-gray-600 mt-2">We'll send you an OTP for verification</p>
        </div>

        <form onSubmit={handleSendOtp}>
          <div className="mb-6">
            <label htmlFor="mobile" className="block text-sm font-medium text-gray-700 mb-1">
              Mobile Number
            </label>
            <div className="flex">
              <div className="flex-shrink-0 z-10 inline-flex items-center py-2.5 px-4 text-sm font-medium text-gray-500 bg-gray-50 border border-r-0 border-gray-300 rounded-l-lg">
                +91
              </div>
              <input
                type="tel"
                id="mobile"
                value={mobileNumber}
                onChange={(e) => setMobileNumber(e.target.value)}
                className="bg-gray-50 border border-gray-300 text-gray-900 text-sm rounded-r-lg focus:ring-cyan-500 focus:border-cyan-500 block w-full p-2.5"
                placeholder="Enter 10-digit mobile number"
                pattern="[0-9]{10}"
                maxLength={10}
                required
              />
            </div>
          </div>

          <Button
            type="submit"
            className="w-full bg-gradient-to-r from-cyan-600 to-cyan-500 hover:from-cyan-700 hover:to-cyan-600 text-white font-bold py-3 px-4 rounded-xl shadow-md"
          >
            Get OTP & Continue
          </Button>
        </form>
      </Modal>
      
      {/* Thin divider line between sections */}
      <div className="w-full border-t border-gray-200 my-0"></div>
      
      {/* Extended How PolicyAdvise Works Section - Full width cyan background */}
      <motion.section
        initial="hidden"
        whileInView="visible"
        viewport={{ once: true, margin: "-100px" }}
        variants={containerVariants}
        className="w-full bg-gradient-to-r from-cyan-50 to-blue-50 shadow-md py-12 mb-1"
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 md:px-8">
          <div className="flex flex-col md:flex-row gap-8">
            {/* Left side - Heading - Centered on mobile, right-aligned on desktop */}
            <motion.div
              variants={itemVariants}
              className="w-full md:w-1/3 flex flex-col items-center md:items-start md:justify-start md:pr-14 pt-4 md:pt-8"
            >
              <h2 className="text-3xl sm:text-4xl lg:text-5xl font-bold bg-gradient-to-r from-gray-800 to-cyan-700 bg-clip-text text-transparent text-center md:text-left">
                How PolicyAdvise Works
              </h2>
            </motion.div>

            {/* Right side - Content */}
            <div className="w-full md:w-2/3">
              {/* Description section */}
              <div className="mb-6">
                <motion.p
                  variants={itemVariants}
                  className="text-gray-600 text-base sm:text-lg mb-4"
                >
                  PolicyAdvise simplifies insurance policy analysis with our AI-powered platform.
                </motion.p>

                {/* Features section - Single white box containing three points */}
                <motion.div
                  variants={featureBoxVariants}
                  whileHover={{ scale: 1.02 }}
                  className="bg-white rounded-xl shadow-lg p-6 sm:p-8 border border-gray-200"
                >
                  {/* Feature 1: Simple 3-Step Process */}
                  <motion.div
                    initial={{ opacity: 0, x: -20 }}
                    whileInView={{ opacity: 1, x: 0 }}
                    viewport={{ once: true }}
                    transition={{ delay: 0.2, duration: 0.4 }}
                    className="flex items-start mb-8"
                  >
                    <motion.div
                      animate={{ rotate: [0, 5, -5, 0] }}
                      transition={{ duration: 3, repeat: Infinity, repeatDelay: 2 }}
                      className="flex-shrink-0 mt-1"
                    >
                      <Shield className="h-8 w-8 text-cyan-600" />
                    </motion.div>
                    <div className="ml-4">
                      <p className="font-bold text-xl text-gray-800">Simple 3-Step Process</p>
                      <p className="text-lg text-gray-600 font-medium">Share your needs → Compare policies → Get unbiased advice</p>
                    </div>
                  </motion.div>

                  {/* Feature 2: AI-Powered Analysis */}
                  <motion.div
                    initial={{ opacity: 0, x: -20 }}
                    whileInView={{ opacity: 1, x: 0 }}
                    viewport={{ once: true }}
                    transition={{ delay: 0.3, duration: 0.4 }}
                    className="flex items-start mb-8"
                  >
                    <motion.div
                      animate={{ scale: [1, 1.1, 1] }}
                      transition={{ duration: 2, repeat: Infinity }}
                      className="flex-shrink-0 mt-1"
                    >
                      <Zap className="h-8 w-8 text-cyan-600" />
                    </motion.div>
                    <div className="ml-4">
                      <p className="font-bold text-xl text-gray-800">AI-Powered Analysis</p>
                      <p className="text-lg text-gray-600 font-medium">Our advanced algorithms analyze policies to find the best match for you</p>
                    </div>
                  </motion.div>

                  {/* Feature 3: Expert Support */}
                  <motion.div
                    initial={{ opacity: 0, x: -20 }}
                    whileInView={{ opacity: 1, x: 0 }}
                    viewport={{ once: true }}
                    transition={{ delay: 0.4, duration: 0.4 }}
                    className="flex items-start"
                  >
                    <motion.div
                      animate={{ y: [0, -5, 0] }}
                      transition={{ duration: 2.5, repeat: Infinity, repeatDelay: 1 }}
                      className="flex-shrink-0 mt-1"
                    >
                      <Award className="h-8 w-8 text-cyan-600" />
                    </motion.div>
                    <div className="ml-4">
                      <p className="font-bold text-xl text-gray-800">Expert Support</p>
                      <p className="text-lg text-gray-600 font-medium">Get help from certified insurance advisors when you need it</p>
                    </div>
                  </motion.div>
                </motion.div>
              </div>

              {/* Video section */}
              <motion.div
                variants={featureBoxVariants}
                whileHover={{ y: -5 }}
                transition={{ type: 'spring', stiffness: 300 }}
              >
                <div className="bg-white rounded-xl shadow-md overflow-hidden border-2 border-transparent hover:border-cyan-300 transition-all duration-300">
                  <div className="relative">
                    <motion.div
                      whileHover={{ scale: 1.02 }}
                      transition={{ duration: 0.3 }}
                    >
                      <video
                        src={developerVideoUrl}
                        controls
                        className="w-full max-h-64 object-contain bg-black"
                        poster="https://images.unsplash.com/photo-1611162617213-7d7a39e9b1d7?ixlib=rb-4.0.3&ixid=M3wxMjA3fDB8MHxwaG90by1wYWdlfHx8fGVufDB8fHx8fA%3D%3D&auto=format&fit=crop&w=1200&q=80"
                      >
                        Your browser does not support the video tag.
                      </video>
                    </motion.div>
                  </div>

                  <div className="p-4 flex justify-between items-center">
                    <div>
                      <p className="font-medium text-gray-800">PolicyAdvise Explainer Video</p>
                      <p className="text-sm text-gray-500">Learn how our platform works in 2 minutes</p>
                    </div>

                    <div className="flex space-x-2">
                      <motion.a
                        whileHover={{ scale: 1.05 }}
                        whileTap={{ scale: 0.95 }}
                        href={developerVideoUrl}
                        download
                        className="bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-700 hover:to-blue-700 text-white px-4 py-2 rounded-lg transition-all shadow-md hover:shadow-lg"
                        aria-label="Download video"
                      >
                        Download
                      </motion.a>
                    </div>
                  </div>
                </div>
              </motion.div>
            </div>
          </div>
        </div>
      </motion.section>
      
      {/* Extended What Customer Know Section - Full width cyan background */}
      <motion.section
        initial="hidden"
        whileInView="visible"
        viewport={{ once: true, margin: "-100px" }}
        variants={containerVariants}
        className="w-full bg-gradient-to-r from-cyan-50 to-blue-50 shadow-md py-12 mb-1"
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 md:px-8">
          <div className="flex flex-col md:flex-row gap-8">
            {/* Left side - What Customer Know (centered with larger heading) */}
            <motion.div
              variants={itemVariants}
              className="w-full md:w-1/3 flex flex-col items-center md:items-start md:justify-start md:pr-24 pt-4 md:pt-8"
            >
              <h2 className="text-3xl sm:text-4xl lg:text-5xl font-bold bg-gradient-to-r from-gray-800 to-cyan-700 bg-clip-text text-transparent text-center md:text-left">
                What Customer Know
              </h2>
            </motion.div>

            {/* Right side - Two Comparison Boxes with larger text */}
            <div className="w-full md:w-2/3 flex flex-col md:flex-row gap-6">
              {/* Traditional Agents Box - Larger text */}
              <motion.div
                variants={featureBoxVariants}
                whileHover={{ y: -8, scale: 1.02 }}
                transition={{ type: 'spring', stiffness: 300, damping: 20 }}
                className="flex-1 bg-white rounded-2xl shadow-xl p-6 border-2 border-red-100 hover:border-red-300 transition-all duration-300"
              >
                <div className="flex items-center mb-5">
                  <motion.div
                    animate={{ rotate: [0, -10, 0] }}
                    transition={{ duration: 3, repeat: Infinity, repeatDelay: 2 }}
                    className="w-14 h-14 rounded-full bg-red-100 flex items-center justify-center mr-4"
                  >
                    <XCircle className="h-8 w-8 text-red-500" />
                  </motion.div>
                  <h2 className="text-2xl font-bold text-gray-800">What Insurance Agents Do</h2>
                </div>

                <div className="space-y-4">
                  {[
                    "Sell policies for their benefit, not yours",
                    "Exploit your lack of knowledge",
                    "Provide half-truths about benefits",
                    "Hide important policy exclusions"
                  ].map((text, idx) => (
                    <motion.div
                      key={idx}
                      custom={idx}
                      variants={comparisonItemVariants}
                      initial="hidden"
                      whileInView="visible"
                      viewport={{ once: true }}
                      whileHover={{ x: 5 }}
                      className="flex items-start"
                    >
                      <div className="flex-shrink-0 mt-1">
                        <XCircle className="h-6 w-6 text-red-500" />
                      </div>
                      <p className="ml-3 text-lg text-gray-700">{text}</p>
                    </motion.div>
                  ))}
                </div>
              </motion.div>
              
              {/* Policy Advisors Box - Larger text */}
              <motion.div
                variants={featureBoxVariants}
                whileHover={{ y: -8, scale: 1.02 }}
                transition={{ type: 'spring', stiffness: 300, damping: 20 }}
                className="flex-1 bg-white rounded-2xl shadow-xl p-6 border-2 border-green-100 hover:border-green-300 transition-all duration-300"
              >
                <div className="flex items-center mb-5">
                  <motion.div
                    animate={{ scale: [1, 1.1, 1] }}
                    transition={{ duration: 2, repeat: Infinity }}
                    className="w-14 h-14 rounded-full bg-green-100 flex items-center justify-center mr-4"
                  >
                    <CheckCircle className="h-8 w-8 text-green-500" />
                  </motion.div>
                  <h2 className="text-2xl font-bold text-gray-800">What Policy Advisors Do</h2>
                </div>

                <div className="space-y-4">
                  {[
                    "Full transparency in policy details",
                    "24/7 availability for assistance",
                    "Offer unbiased advice and expertise",
                    "Guide you to ask key questions"
                  ].map((text, idx) => (
                    <motion.div
                      key={idx}
                      custom={idx}
                      variants={comparisonItemVariants}
                      initial="hidden"
                      whileInView="visible"
                      viewport={{ once: true }}
                      whileHover={{ x: 5 }}
                      className="flex items-start"
                    >
                      <div className="flex-shrink-0 mt-1">
                        <CheckCircle className="h-6 w-6 text-green-500" />
                      </div>
                      <p className="ml-3 text-lg text-gray-700">{text}</p>
                    </motion.div>
                  ))}
                </div>
              </motion.div>
            </div>
          </div>
        </div>
      </motion.section>
      
      {/* Extended Your Benefit Section - Full width cyan background - MODIFIED TO ALIGN HEADING */}
      <motion.section
        initial="hidden"
        whileInView="visible"
        viewport={{ once: true, margin: "-100px" }}
        variants={containerVariants}
        className="w-full bg-gradient-to-r from-cyan-50 to-blue-50 shadow-md py-12 mb-8"
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 md:px-8">
          <div className="flex flex-col md:flex-row gap-8">
            {/* MODIFIED: Changed alignment to match other sections */}
            <motion.div
              variants={itemVariants}
              className="w-full md:w-1/3 flex flex-col items-center md:items-start md:justify-start md:pr-14 pt-4 md:pt-8"
            >
              <h2 className="text-3xl sm:text-4xl lg:text-5xl font-bold bg-gradient-to-r from-gray-800 to-cyan-700 bg-clip-text text-transparent text-center md:text-left">
                Benefits
              </h2>
            </motion.div>

            {/* Right side - Benefits and Image */}
            <div className="w-full md:w-2/3 flex flex-col md:flex-row gap-8">
              {/* Benefits List */}
              <div className="w-full md:w-1/2 space-y-6">
                {[
                  {
                    icon: "💰",
                    title: "Save Money",
                    description: "Avoid unexpected costs and hidden fees with transparent policy information.",
                    gradient: "from-emerald-50 to-green-50",
                    borderColor: "border-emerald-200"
                  },
                  {
                    icon: "🛡️",
                    title: "Better Coverage",
                    description: "Get recommendations that truly suit your needs, not what earns the highest commission.",
                    gradient: "from-blue-50 to-cyan-50",
                    borderColor: "border-blue-200"
                  },
                  {
                    icon: "✨",
                    title: "Peace of Mind",
                    description: "Make informed decisions with complete confidence in your insurance choices.",
                    gradient: "from-purple-50 to-pink-50",
                    borderColor: "border-purple-200"
                  }
                ].map((benefit, idx) => (
                  <motion.div
                    key={idx}
                    custom={idx}
                    variants={benefitCardVariants}
                    initial="hidden"
                    whileInView="visible"
                    viewport={{ once: true }}
                    whileHover={{ y: -5, scale: 1.03 }}
                    transition={{ type: 'spring', stiffness: 300, damping: 20 }}
                    className={`bg-gradient-to-br ${benefit.gradient} rounded-xl shadow-md hover:shadow-xl p-6 border-2 ${benefit.borderColor} transition-all duration-300`}
                  >
                    <div className="flex items-start mb-3">
                      <motion.span
                        animate={{ rotate: [0, 10, -10, 0] }}
                        transition={{ duration: 3, repeat: Infinity, repeatDelay: idx * 1 }}
                        className="text-3xl mr-3"
                      >
                        {benefit.icon}
                      </motion.span>
                      <h3 className="text-xl font-bold text-gray-800">{benefit.title}</h3>
                    </div>
                    <p className="text-gray-700 leading-relaxed">{benefit.description}</p>
                  </motion.div>
                ))}
              </div>

              {/* Image */}
              <motion.div
                variants={itemVariants}
                whileHover={{ scale: 1.05, rotate: 2 }}
                transition={{ type: 'spring', stiffness: 300, damping: 20 }}
                className="w-full md:w-1/2 flex justify-center items-center"
              >
                <div className="relative">
                  <div className="absolute inset-0 bg-gradient-to-br from-cyan-200/30 to-blue-200/30 rounded-xl blur-2xl"></div>
                  <img
                    src="https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?ixlib=rb-4.0.3&ixid=M3wxMjA3fDB8MHxwaG90by1wYWdlfHx8fGVufDB8fHx8fA%3D%3D&auto=format&fit=crop&w=1200&q=80"
                    alt="Insurance benefits illustration"
                    className="rounded-xl shadow-lg w-full max-w-md h-auto relative z-10 border-2 border-white"
                  />
                </div>
              </motion.div>
            </div>
          </div>
        </div>
      </motion.section>

      {/* Feedback Section */}
      <motion.section
        initial="hidden"
        whileInView="visible"
        viewport={{ once: true, margin: "-100px" }}
        variants={containerVariants}
        className="w-full bg-gradient-to-r from-cyan-50 to-blue-50 shadow-md py-12 mb-1"
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 md:px-8">
          <div className="flex flex-col md:flex-row gap-8">
            {/* Left side - Heading */}
            <motion.div
              variants={itemVariants}
              className="w-full md:w-1/3 flex flex-col items-center md:items-start md:justify-start md:pr-14 pt-4 md:pt-8"
            >
              <h2 className="text-3xl sm:text-4xl lg:text-5xl font-bold bg-gradient-to-r from-gray-800 to-cyan-700 bg-clip-text text-transparent text-center md:text-left">
                Share Your Feedback
              </h2>
              <motion.p
                variants={itemVariants}
                className="text-gray-600 text-base sm:text-lg mt-4 text-center md:text-left"
              >
                Help us improve PolicyAdvise with your valuable insights
              </motion.p>
            </motion.div>

            {/* Right side - Feedback Form */}
            <motion.div
              variants={featureBoxVariants}
              className="w-full md:w-2/3"
            >
              <div className="bg-white rounded-xl shadow-lg p-6 sm:p-8 border border-gray-200">
                {feedbackSubmitted ? (
                  <motion.div
                    initial={{ opacity: 0, scale: 0.9 }}
                    animate={{ opacity: 1, scale: 1 }}
                    className="text-center py-8"
                  >
                    <motion.div
                      animate={{ scale: [1, 1.1, 1] }}
                      transition={{ duration: 0.5 }}
                      className="w-16 h-16 mx-auto bg-green-100 rounded-full flex items-center justify-center mb-4"
                    >
                      <CheckCircle className="h-8 w-8 text-green-500" />
                    </motion.div>
                    <h3 className="text-2xl font-bold text-gray-800 mb-2">Thank You!</h3>
                    <p className="text-gray-600">Your feedback has been submitted successfully.</p>
                  </motion.div>
                ) : (
                  <form onSubmit={handleFeedbackSubmit}>
                    {/* Rating Section */}
                    <div className="mb-6">
                      <label className="block text-lg font-semibold text-gray-800 mb-3">
                        How would you rate your experience?
                      </label>
                      <div className="flex gap-2">
                        {[1, 2, 3, 4, 5].map((star) => (
                          <motion.button
                            key={star}
                            type="button"
                            whileHover={{ scale: 1.2 }}
                            whileTap={{ scale: 0.9 }}
                            onClick={() => setFeedbackRating(star)}
                            onMouseEnter={() => setHoveredRating(star)}
                            onMouseLeave={() => setHoveredRating(0)}
                            className="p-1 focus:outline-none"
                          >
                            <Star
                              className={`h-8 w-8 transition-colors ${
                                star <= (hoveredRating || feedbackRating)
                                  ? 'text-yellow-400 fill-yellow-400'
                                  : 'text-gray-300'
                              }`}
                            />
                          </motion.button>
                        ))}
                      </div>
                    </div>

                    {/* Feedback Text Area */}
                    <div className="mb-6">
                      <label htmlFor="feedback" className="block text-lg font-semibold text-gray-800 mb-3">
                        Share your thoughts
                      </label>
                      <textarea
                        id="feedback"
                        value={feedbackText}
                        onChange={(e) => setFeedbackText(e.target.value)}
                        placeholder="Tell us about your experience with PolicyAdvise. What did you like? What can we improve?"
                        rows={4}
                        className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-cyan-500 focus:border-cyan-500 resize-none text-gray-700 placeholder-gray-400"
                        required
                      />
                    </div>

                    {/* Submit Button */}
                    <motion.button
                      type="submit"
                      disabled={feedbackSubmitting || !feedbackText.trim()}
                      whileHover={{ scale: 1.02 }}
                      whileTap={{ scale: 0.98 }}
                      className={`w-full flex items-center justify-center gap-2 py-3 px-6 rounded-xl font-bold text-white shadow-md transition-all ${
                        feedbackSubmitting || !feedbackText.trim()
                          ? 'bg-gray-400 cursor-not-allowed'
                          : 'bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-700 hover:to-blue-700 hover:shadow-lg'
                      }`}
                    >
                      {feedbackSubmitting ? (
                        <>
                          <motion.div
                            animate={{ rotate: 360 }}
                            transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
                            className="w-5 h-5 border-2 border-white border-t-transparent rounded-full"
                          />
                          Submitting...
                        </>
                      ) : (
                        <>
                          <Send className="h-5 w-5" />
                          Submit Feedback
                        </>
                      )}
                    </motion.button>
                  </form>
                )}
              </div>
            </motion.div>
          </div>
        </div>
      </motion.section>

      {/* Footer */}
      <motion.div
        initial={{ opacity: 0 }}
        whileInView={{ opacity: 1 }}
        viewport={{ once: true }}
        transition={{ duration: 0.5 }}
        className="mt-auto p-4 border-t border-gray-200 flex flex-col sm:flex-row items-center justify-center gap-2 sm:gap-6 text-sm text-gray-500"
      >
        {["Privacy", "Terms", "Contact"].map((link, idx) => (
          <motion.a
            key={link}
            href={`#${link.toLowerCase()}`}
            initial={{ opacity: 0, y: 10 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ delay: idx * 0.1, duration: 0.3 }}
            whileHover={{ scale: 1.1, color: '#0891b2' }}
            className="hover:text-cyan-600 transition-colors"
          >
            {link}
          </motion.a>
        ))}
      </motion.div>
    </div>
  );
};

export default HomeScreen;
