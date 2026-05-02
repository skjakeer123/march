import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { ArrowRight, Sparkles, Shield, Users, Award, Clock, CheckCircle, Star, TrendingUp, Zap, XCircle, Check, ChevronDown, Brain, Target, Heart, FileText, Lock, Mail, Database, Cookie, AlertCircle, RefreshCcw, Package, Send, MessageSquare } from 'lucide-react';
import Modal from '../../common/Modal';
import Button from '../../common/Button';
import ProfileForm from '../../common/ProfileForm';
import { apiRequestJSON, withJsonBody } from '../../../services/apiClient';
import { useAuth } from '../../../context/AuthContext';

const HomeScreenModern = ({ onCheckMyPolicyClick, onExplorePolicyTypesClick }) => {
  const { updateUser, isAuthenticated } = useAuth();
  const [showOtpModal, setShowOtpModal] = useState(false);
  const [mobileNumber, setMobileNumber] = useState('');
  const [otp, setOtp] = useState('');
  const [otpSent, setOtpSent] = useState(false);
  const [loading, setLoading] = useState(false);
  const [openFaqIndex, setOpenFaqIndex] = useState(null);
  const [showProfileStep, setShowProfileStep] = useState(false);
  const [verifiedUser, setVerifiedUser] = useState(null);

  // Feedback state
  const [feedbackText, setFeedbackText] = useState('');
  const [feedbackRating, setFeedbackRating] = useState(0);
  const [hoveredRating, setHoveredRating] = useState(0);
  const [feedbackSubmitted, setFeedbackSubmitted] = useState(false);
  const [feedbackSubmitting, setFeedbackSubmitting] = useState(false);

  const handleStartClick = () => {
    if (isAuthenticated) {
      onCheckMyPolicyClick();
    } else {
    onCheckMyPolicyClick();
    }
  };

  const toggleFaq = (index) => {
    setOpenFaqIndex(openFaqIndex === index ? null : index);
  };

  const handleSendOtp = async (e) => {
    e.preventDefault();
    if (mobileNumber.length < 10) {
      alert("Please enter a valid 10-digit mobile number");
      return;
    }
    setLoading(true);
    try {
      const response = await apiRequestJSON('/api/auth/otp/send', withJsonBody({ phone: mobileNumber }));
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

  const handleVerifyOtp = async (e) => {
    e.preventDefault();
    if (otp.length !== 6) {
      alert("Please enter a valid 6-digit OTP");
      return;
    }
    setLoading(true);
    try {
      const response = await apiRequestJSON('/api/auth/otp/verify', withJsonBody({ phone: mobileNumber, otp }));
      if (response.status === 'success') {
        const userData = response.user;
        // Save auth immediately so token is available for profile API call
        updateUser({ user: userData, token: 'mock-jwt-token' });

        // Check if profile is complete
        if (!userData.name || !userData.gender || !userData.age) {
          setVerifiedUser(userData);
          setShowProfileStep(true);
        } else {
          setShowOtpModal(false);
          setMobileNumber('');
          setOtp('');
          setOtpSent(false);
          onCheckMyPolicyClick();
        }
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

  const handleProfileComplete = (updatedUser) => {
    updateUser({ user: updatedUser, token: 'mock-jwt-token' });
    setShowOtpModal(false);
    setShowProfileStep(false);
    setVerifiedUser(null);
    setMobileNumber('');
    setOtp('');
    setOtpSent(false);
    onCheckMyPolicyClick();
  };

  const closeModal = () => {
    setShowOtpModal(false);
    setMobileNumber('');
    setOtp('');
    setOtpSent(false);
    setShowProfileStep(false);
    setVerifiedUser(null);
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

  return (
    <div className="relative min-h-screen overflow-y-auto bg-gradient-to-br from-slate-50 via-cyan-50/30 to-blue-50/30">
      {/* Animated Gradient Mesh Background */}
      <div className="absolute inset-0 overflow-hidden">
        <div className="absolute top-20 left-20 w-96 h-96 bg-cyan-400/20 rounded-full blur-3xl animate-blob"></div>
        <div className="absolute top-40 right-20 w-96 h-96 bg-blue-400/20 rounded-full blur-3xl animate-blob animation-delay-2000"></div>
        <div className="absolute bottom-20 left-1/2 w-96 h-96 bg-purple-400/20 rounded-full blur-3xl animate-blob animation-delay-4000"></div>
      </div>

      {/* Main Content */}
      <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-4 sm:pt-6 lg:pt-8 pb-8">
        {/* Hero Section with Glassmorphism */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
          className="backdrop-blur-xl bg-white/70 border border-white/20 rounded-3xl shadow-2xl p-6 sm:p-8 lg:p-10 mb-8 max-h-[85vh] sm:max-h-none overflow-y-auto"
        >
          <div className="text-center max-w-4xl mx-auto">
            <motion.div
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ delay: 0.2, duration: 0.5 }}
              className="inline-flex items-center gap-2 px-4 py-2 backdrop-blur-lg bg-cyan-500/10 border border-cyan-500/20 rounded-full mb-6"
            >
              <Sparkles className="w-4 h-4 text-cyan-600" />
              <span className="text-sm font-medium text-cyan-700">AI-Powered Insurance Analysis</span>
            </motion.div>

            <motion.h1
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.3, duration: 0.6 }}
              className="text-4xl sm:text-5xl lg:text-6xl xl:text-7xl font-bold mb-4 sm:mb-5 bg-gradient-to-r from-cyan-600 via-blue-600 to-purple-600 bg-clip-text text-transparent leading-tight"
            >
              Get Unbiased Policy Advice
            </motion.h1>

            <motion.p
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.4, duration: 0.6 }}
              className="text-lg sm:text-xl lg:text-2xl text-gray-700 mb-6 sm:mb-8 leading-relaxed"
            >
              AI-powered insurance analysis in seconds.<br />
              Compare 50+ insurers. Zero commission bias.
            </motion.p>

            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.5, duration: 0.6 }}
              className="flex justify-center"
            >
              <motion.button
                whileHover={{ scale: 1.05, y: -2 }}
                whileTap={{ scale: 0.98 }}
                onClick={handleStartClick}
                className="px-8 sm:px-10 py-4 sm:py-5 bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-700 hover:to-blue-700 text-white text-lg sm:text-xl font-semibold rounded-2xl shadow-lg hover:shadow-xl transition-all flex items-center justify-center gap-2"
              >
                Start Free Analysis
                <ArrowRight className="w-5 h-5" />
              </motion.button>
            </motion.div>

            {/* Floating Stats Badges */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.6, duration: 0.6 }}
              className="flex flex-wrap justify-center gap-3 sm:gap-4 mt-4 sm:mt-6"
            >
              {[
                { icon: Brain, value: 'AI-Powered', label: 'Smart Analysis', color: 'cyan' },
                { icon: CheckCircle, value: 'Unbiased', label: 'Zero Commission', color: 'blue' },
                { icon: Award, value: 'Transparent', label: 'Reviews', color: 'purple' }
              ].map((stat, idx) => (
                <motion.div
                  key={idx}
                  initial={{ opacity: 0, scale: 0.8 }}
                  animate={{ opacity: 1, scale: 1 }}
                  transition={{ delay: 0.7 + idx * 0.1, duration: 0.4 }}
                  whileHover={{ scale: 1.1, y: -5 }}
                  className={`backdrop-blur-lg bg-white/40 border border-white/30 rounded-2xl px-6 py-3 shadow-lg`}
                >
                  <stat.icon className={`w-6 h-6 text-${stat.color}-600 mx-auto mb-1`} />
                  <div className={`text-lg font-bold text-${stat.color}-600`}>{stat.value}</div>
                  <div className="text-xs text-gray-600">{stat.label}</div>
                </motion.div>
              ))}
            </motion.div>
          </div>
        </motion.div>

        {/* Bento Grid Section */}
        <motion.div
          initial={{ opacity: 0, y: 40 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.8, duration: 0.6 }}
          className="grid grid-cols-1 md:grid-cols-12 gap-4 mb-12"
        >
          {/* Large Feature Card - AI Analysis */}
          <motion.div
            whileHover={{ scale: 1.02, y: -5 }}
            className="md:col-span-8 md:row-span-2 backdrop-blur-xl bg-gradient-to-br from-white/80 to-cyan-50/50 border border-white/20 rounded-3xl p-8 shadow-xl hover:shadow-2xl transition-all cursor-pointer"
          >
            <div className="flex items-start justify-between mb-6">
              <div>
                <div className="inline-flex items-center gap-2 px-3 py-1 bg-cyan-500/10 rounded-full mb-4">
                  <Brain className="w-4 h-4 text-cyan-600" />
                  <span className="text-sm font-medium text-cyan-700">Our Technology</span>
                </div>
                <h3 className="text-3xl font-bold text-gray-900 mb-3">How Polysee Works</h3>
                <p className="text-lg text-gray-600 leading-relaxed mb-4">
                  Our proprietary AI engine analyzes insurance documents, IRDAI filings, and real customer feedback—delivering insights hidden behind fine print.
                </p>
              </div>
            </div>
            
            {/* What Our AI Does */}
            <div className="space-y-3">
              {[
                { 
                  icon: <FileText className="w-5 h-5 text-green-600" />,
                  title: 'Reads & Simplifies', 
                  desc: 'Breaks down complex clauses into plain language',
                  color: 'from-green-500/10 to-emerald-500/10'
                },
                { 
                  icon: <Target className="w-5 h-5 text-blue-600" />,
                  title: 'Explains with Context', 
                  desc: 'Real-life examples for every feature',
                  color: 'from-blue-500/10 to-cyan-500/10'
                },
                { 
                  icon: <CheckCircle className="w-5 h-5 text-purple-600" />,
                  title: 'Compares Unbiasedly', 
                  desc: 'No sales targets—pure facts and fit',
                  color: 'from-purple-500/10 to-pink-500/10'
                },
                { 
                  icon: <Sparkles className="w-5 h-5 text-orange-600" />,
                  title: 'Learns from You', 
                  desc: 'Refines recommendations based on your profile',
                  color: 'from-orange-500/10 to-amber-500/10'
                }
              ].map((item, idx) => (
                <motion.div 
                  key={idx} 
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: 1 + idx * 0.15 }}
                  className={`backdrop-blur-lg bg-gradient-to-r ${item.color} rounded-xl p-4 hover:shadow-md transition-all border border-white/20`}
                >
                  <div className="flex items-start gap-3">
                    <div className="flex-shrink-0 mt-0.5">
                      {item.icon}
                    </div>
                    <div>
                      <h4 className="text-sm font-bold text-gray-900 mb-1">{item.title}</h4>
                      <p className="text-sm text-gray-600">{item.desc}</p>
                    </div>
                  </div>
                </motion.div>
              ))}
            </div>
          </motion.div>

          {/* Small Card - 24/7 Support */}
          <motion.div
            whileHover={{ scale: 1.05, y: -5 }}
            className="md:col-span-4 backdrop-blur-xl bg-gradient-to-br from-cyan-500/20 to-blue-500/20 border border-white/20 rounded-3xl p-6 shadow-xl hover:shadow-2xl transition-all cursor-pointer"
          >
            <Clock className="w-12 h-12 text-cyan-600 mb-4" />
            <h4 className="text-xl font-bold text-gray-900 mb-2">24/7 AI Support</h4>
            <p className="text-gray-600">Always available to answer your policy questions</p>
          </motion.div>

          {/* Small Card - Expert Verified */}
          <motion.div
            whileHover={{ scale: 1.05, y: -5 }}
            className="md:col-span-4 backdrop-blur-xl bg-gradient-to-br from-blue-500/20 to-purple-500/20 border border-white/20 rounded-3xl p-6 shadow-xl hover:shadow-2xl transition-all cursor-pointer"
          >
            <Award className="w-12 h-12 text-blue-600 mb-4" />
            <h4 className="text-xl font-bold text-gray-900 mb-2">Expert Verified</h4>
            <p className="text-gray-600">Certified insurance advisors validate our AI</p>
          </motion.div>

          {/* Medium Card - Comparison */}
          <motion.div
            whileHover={{ scale: 1.02, y: -5 }}
            className="md:col-span-6 backdrop-blur-xl bg-white/80 border border-white/20 rounded-3xl p-8 shadow-xl hover:shadow-2xl transition-all"
          >
            <TrendingUp className="w-10 h-10 text-green-600 mb-4" />
            <h3 className="text-2xl font-bold text-gray-900 mb-4">Smart Comparison</h3>
            <p className="text-gray-600 mb-6">Compare up to 5 policies side-by-side with AI insights</p>
            
            <div className="space-y-2">
              {['Coverage Benefits', 'Premium Costs', 'Claim Process', 'Hidden Clauses'].map((item, idx) => (
                <div key={idx} className="flex items-center gap-2">
                  <CheckCircle className="w-5 h-5 text-green-600" />
                  <span className="text-gray-700">{item}</span>
                </div>
              ))}
            </div>
          </motion.div>

          {/* Medium Card - Trust Indicators */}
          <motion.div
            whileHover={{ scale: 1.02, y: -5 }}
            className="md:col-span-6 backdrop-blur-xl bg-gradient-to-br from-purple-500/10 to-pink-500/10 border border-white/20 rounded-3xl p-8 shadow-xl hover:shadow-2xl transition-all"
          >
            <h3 className="text-2xl font-bold text-gray-900 mb-6">Loved by Thousands</h3>
            
            {/* Avatar Stack */}
            <div className="flex items-center mb-4">
              <div className="flex -space-x-2">
                {[1, 2, 3, 4, 5].map((i) => (
                  <div
                    key={i}
                    className="w-10 h-10 rounded-full bg-gradient-to-br from-cyan-400 to-blue-500 border-2 border-white flex items-center justify-center text-white font-bold"
                  >
                    {String.fromCharCode(64 + i)}
                  </div>
                ))}
              </div>
              <span className="ml-3 text-gray-600 font-medium">+10,000 users</span>
            </div>

            <div className="backdrop-blur-lg bg-white/40 rounded-xl p-4">
              <div className="flex items-center gap-1 mb-2">
                {[1, 2, 3, 4, 5].map((star) => (
                  <Star key={star} className="w-5 h-5 fill-yellow-400 text-yellow-400" />
                ))}
              </div>
              <p className="text-gray-700 italic">"Best insurance advisor I've used. The AI recommendations were spot-on!"</p>
              <p className="text-sm text-gray-500 mt-2">— Sarah M.</p>
            </div>
          </motion.div>
        </motion.div>

        {/* Why Choose Us Section */}
        <motion.div
          initial={{ opacity: 0, y: 40 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.6 }}
          className="backdrop-blur-xl bg-white/70 border border-white/20 rounded-3xl p-8 sm:p-12 shadow-xl"
        >
          <h2 className="text-4xl font-bold text-center mb-12 bg-gradient-to-r from-cyan-600 to-purple-600 bg-clip-text text-transparent">
            Why Choose PolicyAdvise?
          </h2>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {[
              {
                icon: '💰',
                title: 'Save Money',
                description: 'Avoid unexpected costs and hidden fees with transparent policy information',
                gradient: 'from-emerald-50 to-green-50'
              },
              {
                icon: '🛡️',
                title: 'Better Coverage',
                description: 'Get recommendations that truly suit your needs, not commission-based suggestions',
                gradient: 'from-blue-50 to-cyan-50'
              },
              {
                icon: '✨',
                title: 'Peace of Mind',
                description: 'Make informed decisions with complete confidence in your insurance choices',
                gradient: 'from-purple-50 to-pink-50'
              }
            ].map((benefit, idx) => (
              <motion.div
                key={idx}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: idx * 0.1, duration: 0.5 }}
                whileHover={{ y: -10, scale: 1.05 }}
                className={`bg-gradient-to-br ${benefit.gradient} rounded-2xl p-6 border-2 border-white/50 shadow-lg hover:shadow-xl transition-all`}
              >
                <div className="text-4xl mb-4">{benefit.icon}</div>
                <h3 className="text-xl font-bold text-gray-900 mb-3">{benefit.title}</h3>
                <p className="text-gray-700 leading-relaxed">{benefit.description}</p>
              </motion.div>
            ))}
          </div>
        </motion.div>

        {/* What Customers Know - Comparison Section */}
        <motion.div
          initial={{ opacity: 0, y: 40 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.6 }}
          className="mt-12 backdrop-blur-xl bg-white/70 border border-white/20 rounded-3xl p-8 sm:p-12 shadow-xl"
        >
          <h2 className="text-4xl font-bold text-center mb-4 bg-gradient-to-r from-cyan-600 to-purple-600 bg-clip-text text-transparent">
            What Customers Know
          </h2>
          <p className="text-center text-gray-600 text-lg mb-12 max-w-2xl mx-auto">
            The difference between traditional agents and PolicyAdvise is clear
          </p>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Traditional Agents - Red themed */}
            <motion.div
              initial={{ opacity: 0, x: -20 }}
              whileInView={{ opacity: 1, x: 0 }}
              viewport={{ once: true }}
              transition={{ delay: 0.2, duration: 0.5 }}
              whileHover={{ y: -8, scale: 1.02 }}
              className="backdrop-blur-lg bg-gradient-to-br from-red-50/80 to-orange-50/80 border-2 border-red-200 rounded-2xl p-8 shadow-lg hover:shadow-2xl transition-all"
            >
              <div className="flex items-center gap-4 mb-6">
                <div className="w-14 h-14 rounded-full bg-red-100 flex items-center justify-center flex-shrink-0">
                  <XCircle className="w-8 h-8 text-red-600" />
                </div>
                <h3 className="text-2xl font-bold text-gray-900">What Insurance Agents Do</h3>
              </div>

              <div className="space-y-4">
                {[
                  'Sell policies for their benefit, not yours',
                  'Exploit your lack of knowledge',
                  'Provide half-truths about benefits',
                  'Hide important policy exclusions'
                ].map((item, idx) => (
                  <motion.div
                    key={idx}
                    initial={{ opacity: 0, x: -10 }}
                    whileInView={{ opacity: 1, x: 0 }}
                    viewport={{ once: true }}
                    transition={{ delay: 0.3 + idx * 0.1, duration: 0.4 }}
                    whileHover={{ x: 5 }}
                    className="flex items-start gap-3 p-3 rounded-lg hover:bg-red-100/50 transition-colors"
                  >
                    <XCircle className="w-6 h-6 text-red-600 flex-shrink-0 mt-0.5" />
                    <p className="text-gray-700 text-lg leading-relaxed">{item}</p>
                  </motion.div>
                ))}
              </div>
            </motion.div>

            {/* Policy Advisors - Green themed */}
            <motion.div
              initial={{ opacity: 0, x: 20 }}
              whileInView={{ opacity: 1, x: 0 }}
              viewport={{ once: true }}
              transition={{ delay: 0.2, duration: 0.5 }}
              whileHover={{ y: -8, scale: 1.02 }}
              className="backdrop-blur-lg bg-gradient-to-br from-green-50/80 to-emerald-50/80 border-2 border-green-200 rounded-2xl p-8 shadow-lg hover:shadow-2xl transition-all"
            >
              <div className="flex items-center gap-4 mb-6">
                <div className="w-14 h-14 rounded-full bg-green-100 flex items-center justify-center flex-shrink-0">
                  <CheckCircle className="w-8 h-8 text-green-600" />
                </div>
                <h3 className="text-2xl font-bold text-gray-900">What Policy Advisors Do</h3>
              </div>

              <div className="space-y-4">
                {[
                  'Full transparency in policy details',
                  '24/7 availability for assistance',
                  'Offer unbiased advice and expertise',
                  'Guide you to ask key questions'
                ].map((item, idx) => (
                  <motion.div
                    key={idx}
                    initial={{ opacity: 0, x: 10 }}
                    whileInView={{ opacity: 1, x: 0 }}
                    viewport={{ once: true }}
                    transition={{ delay: 0.3 + idx * 0.1, duration: 0.4 }}
                    whileHover={{ x: 5 }}
                    className="flex items-start gap-3 p-3 rounded-lg hover:bg-green-100/50 transition-colors"
                  >
                    <CheckCircle className="w-6 h-6 text-green-600 flex-shrink-0 mt-0.5" />
                    <p className="text-gray-700 text-lg leading-relaxed">{item}</p>
                  </motion.div>
                ))}
              </div>
            </motion.div>
          </div>
        </motion.div>

        {/* About Us Section - SEO Optimized */}
        <motion.section
          initial={{ opacity: 0, y: 40 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.6 }}
          className="mt-16"
        >
          <div className="text-center mb-12">
            <motion.div
              initial={{ opacity: 0, scale: 0.9 }}
              whileInView={{ opacity: 1, scale: 1 }}
              viewport={{ once: true }}
              className="inline-flex items-center gap-2 px-4 py-2 backdrop-blur-lg bg-blue-500/10 border border-blue-500/20 rounded-full mb-6"
            >
              <Heart className="w-4 h-4 text-blue-600" />
              <span className="text-sm font-medium text-blue-700">About Polysee</span>
            </motion.div>
            <h2 className="text-4xl sm:text-5xl font-bold bg-gradient-to-r from-cyan-600 to-blue-600 bg-clip-text text-transparent mb-4">
              What Makes Us Different
            </h2>
            <p className="text-xl text-gray-600 max-w-3xl mx-auto">
              At Polysee, we believe buying insurance should be simple, unbiased, and personalized. Our AI-powered insurance guide helps you cut through confusing jargon, hidden terms, and marketing bias—so you can make confident, data-driven choices.
            </p>
          </div>

          <div className="grid md:grid-cols-2 gap-8 mb-12">
            {/* Mission Card */}
            <motion.div
              initial={{ opacity: 0, x: -20 }}
              whileInView={{ opacity: 1, x: 0 }}
              viewport={{ once: true }}
              transition={{ delay: 0.2 }}
              className="backdrop-blur-xl bg-white/70 border border-white/20 rounded-2xl p-8 shadow-xl hover:shadow-2xl transition-all duration-300"
            >
              <div className="flex items-center gap-3 mb-4">
                <div className="p-3 bg-gradient-to-br from-cyan-500 to-blue-600 rounded-xl">
                  <Target className="w-6 h-6 text-white" />
                </div>
                <h3 className="text-2xl font-bold text-gray-900">Our Mission</h3>
              </div>
              <p className="text-gray-700 text-lg leading-relaxed mb-4">
                We started Polysee with a clear goal: To make insurance easy to understand and completely transparent for every Indian household.
              </p>
              <p className="text-gray-600 leading-relaxed">
                Whether you're buying your first health policy or comparing plans for your parents, Polysee acts as your <strong className="text-cyan-700">AI insurance assistant</strong>—explaining every clause, comparing options, and identifying what truly fits your needs.
              </p>
            </motion.div>

            {/* How It Works Card */}
            <motion.div
              initial={{ opacity: 0, x: 20 }}
              whileInView={{ opacity: 1, x: 0 }}
              viewport={{ once: true }}
              transition={{ delay: 0.3 }}
              className="backdrop-blur-xl bg-white/70 border border-white/20 rounded-2xl p-8 shadow-xl hover:shadow-2xl transition-all duration-300"
            >
              <div className="flex items-center gap-3 mb-4">
                <div className="p-3 bg-gradient-to-br from-purple-500 to-pink-600 rounded-xl">
                  <Brain className="w-6 h-6 text-white" />
                </div>
                <h3 className="text-2xl font-bold text-gray-900">How Our AI Insurance Guide Works</h3>
              </div>
              <p className="text-gray-600 mb-4 leading-relaxed">
                Our proprietary AI engine analyses insurance documents, IRDAI filings, and real customer feedback to generate insights that are usually hidden behind fine print.
              </p>
              <div className="space-y-3">
                <div className="flex items-start gap-3">
                  <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0 mt-1" />
                  <div>
                    <strong className="text-gray-900">Reads and Simplifies Policies:</strong>
                    <span className="text-gray-600"> Breaks down complex clauses like copayment, room rent limit, or disease sub-limit into plain language</span>
                  </div>
                </div>
                <div className="flex items-start gap-3">
                  <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0 mt-1" />
                  <div>
                    <strong className="text-gray-900">Explains with Context:</strong>
                    <span className="text-gray-600"> Gives real-life examples (e.g., "If your bill is ₹1 lakh and copayment is 20%, you'll pay ₹20,000")</span>
                  </div>
                </div>
                <div className="flex items-start gap-3">
                  <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0 mt-1" />
                  <div>
                    <strong className="text-gray-900">Compares Policies Unbiasedly:</strong>
                    <span className="text-gray-600"> Unlike traditional agents or aggregators, our AI has <strong>no sales targets</strong>—it compares purely based on facts and fit</span>
                  </div>
                </div>
                <div className="flex items-start gap-3">
                  <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0 mt-1" />
                  <div>
                    <strong className="text-gray-900">Learns from You:</strong>
                    <span className="text-gray-600"> The more you interact, the more our system refines recommendations for your health profile, family size, and budget</span>
                  </div>
                </div>
              </div>
              <p className="text-gray-700 mt-4 italic">
                In short, Polysee isn't selling insurance—it's guiding you to the right one.
              </p>
            </motion.div>
          </div>

          {/* Key Differentiators */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ delay: 0.4 }}
            className="backdrop-blur-xl bg-gradient-to-br from-cyan-500/10 to-blue-500/10 border border-white/20 rounded-2xl p-8 shadow-xl"
          >
            <div className="grid sm:grid-cols-3 gap-6">
              <div className="flex items-start gap-4">
                <div className="p-3 bg-green-100 rounded-xl">
                  <CheckCircle className="w-6 h-6 text-green-600" />
                </div>
                <div>
                  <h4 className="text-xl font-bold text-gray-900 mb-2">1. Unbiased Advice</h4>
                  <p className="text-gray-700">We don't push any insurer's product. Our AI model ranks policies based on transparency, benefits, and exclusions—not commissions.</p>
                </div>
              </div>
              <div className="flex items-start gap-4">
                <div className="p-3 bg-blue-100 rounded-xl">
                  <Users className="w-6 h-6 text-blue-600" />
                </div>
                <div>
                  <h4 className="text-xl font-bold text-gray-900 mb-2">2. Human-Level Simplicity</h4>
                  <p className="text-gray-700">Insurance can be complex, but your answers shouldn't be. We built Polysee's responses to sound conversational, human, and easy to grasp—even for first-time buyers.</p>
                </div>
              </div>
              <div className="flex items-start gap-4">
                <div className="p-3 bg-purple-100 rounded-xl">
                  <Award className="w-6 h-6 text-purple-600" />
                </div>
                <div>
                  <h4 className="text-xl font-bold text-gray-900 mb-2">3. Built by Industry Experts</h4>
                  <p className="text-gray-700">Our founding team combines deep experience in data analytics, AI, and financial services—IIT and IIM alumni with over a decade in the industry.</p>
                </div>
              </div>
            </div>
          </motion.div>
        </motion.section>

        {/* FAQ Section - SEO Optimized with Schema */}
        <motion.section
          id="faq-section"
          initial={{ opacity: 0, y: 40 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.6 }}
          className="mt-16"
        >
          <div className="text-center mb-12">
            <motion.div
              initial={{ opacity: 0, scale: 0.9 }}
              whileInView={{ opacity: 1, scale: 1 }}
              viewport={{ once: true }}
              className="inline-flex items-center gap-2 px-4 py-2 backdrop-blur-lg bg-purple-500/10 border border-purple-500/20 rounded-full mb-6"
            >
              <FileText className="w-4 h-4 text-purple-600" />
              <span className="text-sm font-medium text-purple-700">Insurance Knowledge</span>
            </motion.div>
            <h2 className="text-4xl sm:text-5xl font-bold bg-gradient-to-r from-purple-600 to-pink-600 bg-clip-text text-transparent mb-4">
              Frequently Asked Questions
            </h2>
            <p className="text-xl text-gray-600 max-w-3xl mx-auto">
              Everything you need to know about health insurance in India
            </p>
          </div>

          <div className="space-y-4 max-w-4xl mx-auto">
            {[
              {
                question: "What is Health Insurance & Why It's Essential?",
                answer: "Health insurance is your financial safety net against rising medical expenses. In India, even a short hospital stay can easily cost several lakhs. Without a robust plan, you risk depleting savings or going into debt. By choosing the right plan, you protect your family, retain peace of mind, and ensure access to quality care."
              },
              {
                question: "Why You Need More Than Just an Employer Plan?",
                answer: "Relying solely on your employer's health coverage might leave you exposed. Many corporate plans have limited sums insured, restricted networks, or higher co-payment clauses. An independent plan gives you flexibility, customised cover, and control—especially useful if you switch jobs, start a family, or live in a metro city."
              },
              {
                question: "What is Co-payment Clause?",
                answer: "If your policy has a 20% co-payment, you'll pay ₹20,000 on a ₹1 lakh claim. That small premium saving can become a huge cost later. Avoid or minimise co-payments unless you're fully aware."
              },
              {
                question: "What are Room Rent & Category Limits?",
                answer: "Some insurers cap room rent at ₹5,000/day or restrict you to a shared ward. If you stay in a ₹10,000/day AC room, many expenses may be excluded. Prefer plans with no or minimal room-rent caps."
              },
              {
                question: "What are Disease-Wise Sub-Limits & Waiting Periods?",
                answer: "A policy might cover ₹10 lakh but limit cardiovascular treatment to ₹2.5 lakh. Or it may require 2-3 years' wait for pre-existing conditions (like diabetes). Always check these clauses carefully."
              },
              {
                question: "What are Day-Care Treatments + Pre/Post Hospitalisation?",
                answer: "Modern treatments often happen as day-care (dialysis, chemo, cataracts). Good plans include those and cover diagnostics before and medication after hospitalisation (30-60 days+)."
              },
              {
                question: "What is Restoration Benefit & No-Claim Bonus?",
                answer: "If your sum insured gets exhausted, will it be restored mid-year? A strong policy gives you a bonus for no claims, or restores your cover so you're still protected if another illness strikes."
              },
              {
                question: "What happens if I'm hospitalised the next day after buying the policy?",
                answer: "Some plans impose a waiting period for new or pre-existing diseases. You may not receive full benefits right away—so check how quickly your cover becomes effective."
              },
              {
                question: "Can I include my parents in a family floater plan?",
                answer: "Yes—but many plans only include spouse and children. Covering parents often requires a separate senior-citizen plan or higher premium."
              },
              {
                question: "Will I be covered all over India?",
                answer: "Some policies restrict you to specific zones or networks. Opt for one with nationwide cashless hospital network to ensure flexibility."
              }
            ].map((faq, index) => (
              <motion.div
                key={index}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: index * 0.1 }}
                className="backdrop-blur-xl bg-white/70 border border-white/20 rounded-2xl overflow-hidden shadow-lg hover:shadow-xl transition-all duration-300"
              >
                <button
                  onClick={() => toggleFaq(index)}
                  className="w-full px-6 py-5 flex items-center justify-between text-left hover:bg-white/50 transition-colors"
                  aria-expanded={openFaqIndex === index}
                >
                  <h3 className="text-lg font-semibold text-gray-900 pr-4">
                    {faq.question}
                  </h3>
                  <motion.div
                    animate={{ rotate: openFaqIndex === index ? 180 : 0 }}
                    transition={{ duration: 0.3 }}
                    className="flex-shrink-0"
                  >
                    <ChevronDown className="w-6 h-6 text-gray-600" />
                  </motion.div>
                </button>
                
                <AnimatePresence>
                  {openFaqIndex === index && (
                    <motion.div
                      initial={{ height: 0, opacity: 0 }}
                      animate={{ height: "auto", opacity: 1 }}
                      exit={{ height: 0, opacity: 0 }}
                      transition={{ duration: 0.3 }}
                    >
                      <div className="px-6 pb-5 pt-2">
                        <p className="text-gray-700 leading-relaxed">
                          {faq.answer}
                        </p>
                      </div>
                    </motion.div>
                  )}
                </AnimatePresence>
              </motion.div>
            ))}
          </div>
        </motion.section>

        {/* Data Privacy Section */}
        <motion.section
          initial={{ opacity: 0, y: 40 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.6 }}
          className="mt-16"
        >
          <div className="text-center mb-12">
            <motion.div
              initial={{ opacity: 0, scale: 0.9 }}
              whileInView={{ opacity: 1, scale: 1 }}
              viewport={{ once: true }}
              className="inline-flex items-center gap-2 px-4 py-2 backdrop-blur-lg bg-green-500/10 border border-green-500/20 rounded-full mb-6"
            >
              <Lock className="w-4 h-4 text-green-600" />
              <span className="text-sm font-medium text-green-700">Your Data is Safe</span>
            </motion.div>
            <h2 className="text-4xl sm:text-5xl font-bold bg-gradient-to-r from-green-600 to-emerald-600 bg-clip-text text-transparent mb-4">
              Data Privacy Policy
            </h2>
            <p className="text-xl text-gray-600 max-w-3xl mx-auto">
              We take your privacy seriously. Here's how we protect your information.
            </p>
          </div>

          <div className="grid md:grid-cols-2 gap-6 mb-8">
            {/* Data We Collect */}
            <motion.div
              initial={{ opacity: 0, x: -20 }}
              whileInView={{ opacity: 1, x: 0 }}
              viewport={{ once: true }}
              transition={{ delay: 0.1 }}
              className="backdrop-blur-xl bg-white/70 border border-white/20 rounded-2xl p-6 shadow-xl hover:shadow-2xl transition-all"
            >
              <div className="flex items-center gap-3 mb-4">
                <div className="p-3 bg-gradient-to-br from-blue-500 to-cyan-600 rounded-xl">
                  <Database className="w-5 h-5 text-white" />
                </div>
                <h3 className="text-xl font-bold text-gray-900">Data We Collect</h3>
              </div>
              <ul className="space-y-3">
                <li className="flex items-start gap-3">
                  <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0 mt-0.5" />
                  <span className="text-gray-700">Basic user identifiers such as email and phone number used solely for validating paid access.</span>
                </li>
                <li className="flex items-start gap-3">
                  <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0 mt-0.5" />
                  <span className="text-gray-700">System usage analytics for service improvement.</span>
                </li>
              </ul>
            </motion.div>

            {/* How Data Is Used */}
            <motion.div
              initial={{ opacity: 0, x: 20 }}
              whileInView={{ opacity: 1, x: 0 }}
              viewport={{ once: true }}
              transition={{ delay: 0.2 }}
              className="backdrop-blur-xl bg-white/70 border border-white/20 rounded-2xl p-6 shadow-xl hover:shadow-2xl transition-all"
            >
              <div className="flex items-center gap-3 mb-4">
                <div className="p-3 bg-gradient-to-br from-purple-500 to-pink-600 rounded-xl">
                  <Target className="w-5 h-5 text-white" />
                </div>
                <h3 className="text-xl font-bold text-gray-900">How Data Is Used</h3>
              </div>
              <ul className="space-y-3">
                <li className="flex items-start gap-3">
                  <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0 mt-0.5" />
                  <span className="text-gray-700">To verify access to premium features</span>
                </li>
                <li className="flex items-start gap-3">
                  <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0 mt-0.5" />
                  <span className="text-gray-700">To improve AI model performance and enhance user experience</span>
                </li>
                <li className="flex items-start gap-3">
                  <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0 mt-0.5" />
                  <span className="text-gray-700">To respond to user queries or support requests</span>
                </li>
              </ul>
            </motion.div>

            {/* No Sale or External Sharing */}
            <motion.div
              initial={{ opacity: 0, x: -20 }}
              whileInView={{ opacity: 1, x: 0 }}
              viewport={{ once: true }}
              transition={{ delay: 0.3 }}
              className="backdrop-blur-xl bg-gradient-to-br from-green-50/80 to-emerald-50/80 border-2 border-green-200 rounded-2xl p-6 shadow-xl hover:shadow-2xl transition-all"
            >
              <div className="flex items-center gap-3 mb-4">
                <div className="p-3 bg-gradient-to-br from-green-500 to-emerald-600 rounded-xl">
                  <Shield className="w-5 h-5 text-white" />
                </div>
                <h3 className="text-xl font-bold text-gray-900">No Sale or External Sharing</h3>
              </div>
              <ul className="space-y-3">
                <li className="flex items-start gap-3">
                  <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0 mt-0.5" />
                  <span className="text-gray-700">We do not sell, rent, trade, or leverage user personal data for marketing or third-party use.</span>
                </li>
                <li className="flex items-start gap-3">
                  <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0 mt-0.5" />
                  <span className="text-gray-700">Personal data is not shared with insurers or advertisers.</span>
                </li>
                <li className="flex items-start gap-3">
                  <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0 mt-0.5" />
                  <span className="text-gray-700">Data is never used for profiling beyond product access identification.</span>
                </li>
              </ul>
            </motion.div>

            {/* Data Security & User Rights */}
            <motion.div
              initial={{ opacity: 0, x: 20 }}
              whileInView={{ opacity: 1, x: 0 }}
              viewport={{ once: true }}
              transition={{ delay: 0.4 }}
              className="backdrop-blur-xl bg-white/70 border border-white/20 rounded-2xl p-6 shadow-xl hover:shadow-2xl transition-all"
            >
              <div className="flex items-center gap-3 mb-4">
                <div className="p-3 bg-gradient-to-br from-orange-500 to-amber-600 rounded-xl">
                  <Lock className="w-5 h-5 text-white" />
                </div>
                <h3 className="text-xl font-bold text-gray-900">Data Security & User Rights</h3>
              </div>
              <p className="text-gray-700 mb-4">
                We use reasonable security measures to protect stored information. Users may request data deletion by contacting support.
              </p>
              <p className="text-gray-700 font-medium mb-2">Users may request:</p>
              <ul className="space-y-2">
                <li className="flex items-start gap-3">
                  <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0 mt-0.5" />
                  <span className="text-gray-700">Correction or update of personal information</span>
                </li>
                <li className="flex items-start gap-3">
                  <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0 mt-0.5" />
                  <span className="text-gray-700">Deletion of stored data</span>
                </li>
                <li className="flex items-start gap-3">
                  <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0 mt-0.5" />
                  <span className="text-gray-700">Details on stored information</span>
                </li>
              </ul>
              <div className="mt-4 flex items-center gap-2 text-cyan-600">
                <Mail className="w-4 h-4" />
                <a href="mailto:info@hiperionai.com" className="hover:underline font-medium">info@hiperionai.com</a>
              </div>
            </motion.div>
          </div>

          {/* Cookies & Disclaimer */}
          <div className="grid md:grid-cols-2 gap-6">
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ delay: 0.5 }}
              className="backdrop-blur-xl bg-white/70 border border-white/20 rounded-2xl p-6 shadow-xl"
            >
              <div className="flex items-center gap-3 mb-3">
                <Cookie className="w-6 h-6 text-amber-600" />
                <h4 className="text-lg font-bold text-gray-900">Cookies</h4>
              </div>
              <p className="text-gray-700">
                Anonymized cookies may be used for analytics and UI enhancements.
              </p>
            </motion.div>

            <motion.div
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ delay: 0.6 }}
              className="backdrop-blur-xl bg-gradient-to-br from-amber-50/80 to-orange-50/80 border-2 border-amber-200 rounded-2xl p-6 shadow-xl"
            >
              <div className="flex items-center gap-3 mb-3">
                <AlertCircle className="w-6 h-6 text-amber-600" />
                <h4 className="text-lg font-bold text-gray-900">Disclaimer</h4>
              </div>
              <p className="text-gray-700">
                polysee.in provides AI-generated insurance guidance for informational and educational use only. We are not responsible for final insurance decisions made by users or accuracy variations between estimated and actual premium or policy coverage.
              </p>
            </motion.div>
          </div>
        </motion.section>

        {/* Shipping & Delivery Section */}
        <motion.section
          initial={{ opacity: 0, y: 40 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.6 }}
          className="mt-16"
        >
          <div className="text-center mb-8">
            <motion.div
              initial={{ opacity: 0, scale: 0.9 }}
              whileInView={{ opacity: 1, scale: 1 }}
              viewport={{ once: true }}
              className="inline-flex items-center gap-2 px-4 py-2 backdrop-blur-lg bg-indigo-500/10 border border-indigo-500/20 rounded-full mb-6"
            >
              <Package className="w-4 h-4 text-indigo-600" />
              <span className="text-sm font-medium text-indigo-700">Delivery</span>
            </motion.div>
            <h2 className="text-4xl sm:text-5xl font-bold bg-gradient-to-r from-indigo-600 to-violet-600 bg-clip-text text-transparent mb-4">
              Shipping & Delivery
            </h2>
          </div>

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="max-w-3xl mx-auto backdrop-blur-xl bg-gradient-to-br from-indigo-50/80 to-violet-50/80 border border-indigo-200 rounded-2xl p-8 shadow-xl"
          >
            <div className="flex items-start gap-4">
              <div className="p-3 bg-gradient-to-br from-indigo-500 to-violet-600 rounded-xl flex-shrink-0">
                <Zap className="w-6 h-6 text-white" />
              </div>
              <div>
                <h3 className="text-xl font-bold text-gray-800 mb-2">Instant Digital Access</h3>
                <p className="text-gray-700 leading-relaxed">
                  Given our offering is an <span className="text-indigo-600 font-semibold">online service</span>, the time for premium users to avail it would be <span className="text-indigo-600 font-semibold">immediate</span> and valid till a month unless purchased again.
                </p>
                <div className="mt-4 flex flex-wrap gap-3">
                  <span className="inline-flex items-center gap-2 px-3 py-1.5 bg-white/60 border border-indigo-200 rounded-full text-sm text-indigo-700">
                    <CheckCircle className="w-4 h-4 text-green-600" />
                    Instant activation
                  </span>
                  <span className="inline-flex items-center gap-2 px-3 py-1.5 bg-white/60 border border-indigo-200 rounded-full text-sm text-indigo-700">
                    <Clock className="w-4 h-4 text-indigo-600" />
                    Valid for 1 month
                  </span>
                  <span className="inline-flex items-center gap-2 px-3 py-1.5 bg-white/60 border border-indigo-200 rounded-full text-sm text-indigo-700">
                    <Sparkles className="w-4 h-4 text-violet-600" />
                    No physical shipping
                  </span>
                </div>
              </div>
            </div>
          </motion.div>
        </motion.section>

        {/* Cancellations & Refund Policy Section */}
        <motion.section
          initial={{ opacity: 0, y: 40 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.6 }}
          className="mt-16"
        >
          <div className="text-center mb-8">
            <motion.div
              initial={{ opacity: 0, scale: 0.9 }}
              whileInView={{ opacity: 1, scale: 1 }}
              viewport={{ once: true }}
              className="inline-flex items-center gap-2 px-4 py-2 backdrop-blur-lg bg-purple-500/10 border border-purple-500/20 rounded-full mb-6"
            >
              <RefreshCcw className="w-4 h-4 text-purple-600" />
              <span className="text-sm font-medium text-purple-700">Refund Policy</span>
            </motion.div>
            <h2 className="text-4xl sm:text-5xl font-bold bg-gradient-to-r from-purple-600 to-pink-600 bg-clip-text text-transparent mb-4">
              Cancellations & Refunds
            </h2>
          </div>

          <div className="max-w-4xl mx-auto">
            <div className="grid md:grid-cols-2 gap-6 mb-6">
              <motion.div
                initial={{ opacity: 0, x: -20 }}
                whileInView={{ opacity: 1, x: 0 }}
                viewport={{ once: true }}
                className="backdrop-blur-xl bg-amber-50/80 border border-amber-200 rounded-2xl p-6 shadow-xl"
              >
                <div className="flex items-start gap-3">
                  <Shield className="w-6 h-6 text-amber-600 flex-shrink-0 mt-0.5" />
                  <p className="text-gray-700">
                    polysee.in offers <span className="text-amber-600 font-semibold">one-time premium access</span>, not recurring subscriptions. No cancellation option once purchased.
                  </p>
                </div>
              </motion.div>

              <motion.div
                initial={{ opacity: 0, x: 20 }}
                whileInView={{ opacity: 1, x: 0 }}
                viewport={{ once: true }}
                className="backdrop-blur-xl bg-white/70 border border-white/20 rounded-2xl p-6 shadow-xl"
              >
                <p className="text-gray-700 mb-3">
                  Payments are <span className="text-red-500 font-medium">non-refundable</span>, except for:
                </p>
                <div className="space-y-2">
                  <div className="flex items-center gap-2">
                    <CheckCircle className="w-5 h-5 text-green-600" />
                    <span className="text-gray-600">Accidental duplicate transactions</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <CheckCircle className="w-5 h-5 text-green-600" />
                    <span className="text-gray-600">Technical billing issues with proof</span>
                  </div>
                </div>
              </motion.div>
            </div>

            <motion.div
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              className="backdrop-blur-xl bg-white/70 border border-white/20 rounded-2xl p-6 shadow-xl"
            >
              <p className="text-gray-700 mb-3">
                <span className="font-semibold">To request a refund:</span> Email{' '}
                <a href="mailto:info@hiperionai.com" className="text-cyan-600 hover:underline">info@hiperionai.com</a> with:
              </p>
              <div className="flex flex-wrap gap-3 mb-4">
                <span className="inline-flex items-center gap-2 px-4 py-2 bg-cyan-50 border border-cyan-200 rounded-full text-sm text-cyan-700">
                  <span className="w-5 h-5 rounded-full bg-cyan-500 text-white text-xs flex items-center justify-center font-bold">1</span>
                  Registered email
                </span>
                <span className="inline-flex items-center gap-2 px-4 py-2 bg-cyan-50 border border-cyan-200 rounded-full text-sm text-cyan-700">
                  <span className="w-5 h-5 rounded-full bg-cyan-500 text-white text-xs flex items-center justify-center font-bold">2</span>
                  Payment screenshot
                </span>
                <span className="inline-flex items-center gap-2 px-4 py-2 bg-cyan-50 border border-cyan-200 rounded-full text-sm text-cyan-700">
                  <span className="w-5 h-5 rounded-full bg-cyan-500 text-white text-xs flex items-center justify-center font-bold">3</span>
                  Transaction reference
                </span>
              </div>
              <p className="text-purple-600 font-medium">
                Refund requests must be raised within 7 days of purchase.
              </p>
            </motion.div>
          </div>
        </motion.section>

        {/* Terms and Conditions Section */}
        <motion.section
          initial={{ opacity: 0, y: 40 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.6 }}
          className="mt-16"
        >
          <div className="text-center mb-8">
            <motion.div
              initial={{ opacity: 0, scale: 0.9 }}
              whileInView={{ opacity: 1, scale: 1 }}
              viewport={{ once: true }}
              className="inline-flex items-center gap-2 px-4 py-2 backdrop-blur-lg bg-blue-500/10 border border-blue-500/20 rounded-full mb-6"
            >
              <FileText className="w-4 h-4 text-blue-600" />
              <span className="text-sm font-medium text-blue-700">Legal</span>
            </motion.div>
            <h2 className="text-4xl sm:text-5xl font-bold bg-gradient-to-r from-blue-600 to-cyan-600 bg-clip-text text-transparent mb-4">
              Terms and Conditions
            </h2>
          </div>

          <div className="max-w-4xl mx-auto backdrop-blur-xl bg-white/70 border border-white/20 rounded-2xl p-8 shadow-xl">
            <div className="grid md:grid-cols-2 gap-8">
              <div>
                <h4 className="font-bold text-gray-800 mb-3 flex items-center gap-2">
                  <Sparkles className="w-5 h-5 text-cyan-600" />
                  Nature of Service
                </h4>
                <ul className="space-y-2 text-gray-600 text-sm">
                  <li className="flex items-start gap-2">
                    <span className="text-cyan-500 mt-1">•</span>
                    AI-generated insurance guidance based on publicly available data
                  </li>
                  <li className="flex items-start gap-2">
                    <span className="text-cyan-500 mt-1">•</span>
                    Not an IRDAI-licensed agent, broker, or web aggregator
                  </li>
                  <li className="flex items-start gap-2">
                    <span className="text-cyan-500 mt-1">•</span>
                    We do not sell policies or earn commissions
                  </li>
                </ul>
              </div>

              <div>
                <h4 className="font-bold text-gray-800 mb-3 flex items-center gap-2">
                  <Users className="w-5 h-5 text-purple-600" />
                  User Responsibility
                </h4>
                <p className="text-gray-600 text-sm">
                  Users must provide accurate information and assume full responsibility for decisions based on AI insights. We do not guarantee accuracy of premium calculations.
                </p>
              </div>
            </div>

            <div className="mt-6 bg-amber-50 border border-amber-200 rounded-xl p-4">
              <div className="flex items-start gap-3">
                <AlertCircle className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" />
                <div>
                  <h4 className="font-bold text-gray-800 mb-1">Limitation of Liability</h4>
                  <p className="text-gray-600 text-sm">
                    polysee.in is not liable for financial loss, claim denial, policy misinterpretation, or service disruptions.
                  </p>
                </div>
              </div>
            </div>

            <div className="mt-6 flex flex-wrap gap-4 pt-4 border-t border-gray-200">
              <div className="flex items-center gap-2 text-gray-600 text-sm">
                <Mail className="w-4 h-4 text-cyan-600" />
                <span>Contact: </span>
                <a href="mailto:info@hiperionai.com" className="text-cyan-600 hover:underline">info@hiperionai.com</a>
              </div>
              <div className="text-gray-600 text-sm">
                <span>Governing Law: </span>
                <span className="font-medium">Laws of India</span>
              </div>
            </div>
          </div>
        </motion.section>

        {/* Feedback Section */}
        <motion.section
          initial={{ opacity: 0, y: 40 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.6 }}
          className="mt-16"
        >
          <div className="text-center mb-8">
            <motion.div
              initial={{ opacity: 0, scale: 0.9 }}
              whileInView={{ opacity: 1, scale: 1 }}
              viewport={{ once: true }}
              className="inline-flex items-center gap-2 px-4 py-2 backdrop-blur-lg bg-cyan-500/10 border border-cyan-500/20 rounded-full mb-6"
            >
              <MessageSquare className="w-4 h-4 text-cyan-600" />
              <span className="text-sm font-medium text-cyan-700">We Value Your Input</span>
            </motion.div>
            <h2 className="text-4xl sm:text-5xl font-bold bg-gradient-to-r from-cyan-600 to-blue-600 bg-clip-text text-transparent mb-4">
              Share Your Feedback
            </h2>
            <p className="text-xl text-gray-600 max-w-3xl mx-auto">
              Help us improve PolicyAdvise with your valuable insights
            </p>
          </div>

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="max-w-2xl mx-auto backdrop-blur-xl bg-white/70 border border-white/20 rounded-2xl p-8 shadow-xl"
          >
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
                  <div className="flex gap-2 justify-center">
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
                          className={`h-10 w-10 transition-colors ${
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
                    className="w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-cyan-500 focus:border-cyan-500 resize-none text-gray-700 placeholder-gray-400 bg-white/60"
                    required
                  />
                </div>

                {/* Submit Button */}
                <motion.button
                  type="submit"
                  disabled={feedbackSubmitting || !feedbackText.trim()}
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                  className={`w-full flex items-center justify-center gap-2 py-4 px-6 rounded-xl font-bold text-white shadow-lg transition-all ${
                    feedbackSubmitting || !feedbackText.trim()
                      ? 'bg-gray-400 cursor-not-allowed'
                      : 'bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-700 hover:to-blue-700 hover:shadow-xl'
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
          </motion.div>
        </motion.section>

        {/* CTA Section */}
        <motion.div
          initial={{ opacity: 0, y: 40 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.6 }}
          className="mt-16 text-center backdrop-blur-xl bg-gradient-to-br from-cyan-500/20 to-blue-500/20 border border-white/20 rounded-3xl p-12 shadow-xl"
        >
          <h2 className="text-4xl font-bold text-gray-900 mb-4">Ready to Get Started?</h2>
          <p className="text-xl text-gray-700 mb-8">Join thousands of users who trust PolicyAdvise</p>

          <motion.button
            whileHover={{ scale: 1.05, y: -2 }}
            whileTap={{ scale: 0.98 }}
            onClick={handleStartClick}
            className="px-12 py-5 bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-700 hover:to-blue-700 text-white text-xl font-semibold rounded-2xl shadow-lg hover:shadow-xl transition-all inline-flex items-center gap-3"
          >
            Start Your Free Analysis
            <ArrowRight className="w-6 h-6" />
          </motion.button>
        </motion.div>
      </div>

      {/* OTP Modal - Modernized */}
      <Modal isOpen={showOtpModal} onClose={closeModal} size="sm" contentClassName="p-0">
        <div className="relative backdrop-blur-xl bg-gradient-to-br from-white/95 to-cyan-50/90 rounded-3xl overflow-hidden">
          {/* Decorative gradient background */}
          <div className="absolute inset-0 bg-gradient-to-br from-cyan-500/10 via-blue-500/5 to-purple-500/10 -z-10"></div>

          <div className="p-8">
            {showProfileStep && verifiedUser ? (
              <ProfileForm userId={verifiedUser.id} onComplete={handleProfileComplete} />
            ) : (
              <>
                {/* Icon with gradient background */}
                <motion.div
                  initial={{ scale: 0 }}
                  animate={{ scale: 1 }}
                  transition={{ type: "spring", duration: 0.5 }}
                  className="text-center mb-6"
                >
                  <div className="mx-auto bg-gradient-to-br from-cyan-500 to-blue-600 w-20 h-20 rounded-2xl flex items-center justify-center mb-4 shadow-xl">
                    <Shield className="h-10 w-10 text-white" />
                  </div>
                  <h2 className="text-3xl font-bold bg-gradient-to-r from-cyan-600 to-blue-600 bg-clip-text text-transparent mb-2">
                    Start Your Free Analysis
                  </h2>
                  <p className="text-gray-600">We'll send you an OTP for secure verification</p>
                </motion.div>

                <form onSubmit={otpSent ? handleVerifyOtp : handleSendOtp} className="space-y-6">
                  {!otpSent ? (
                    <div>
                      <label htmlFor="mobile" className="block text-sm font-semibold text-gray-700 mb-2">
                        Mobile Number
                      </label>
                      <div className="flex gap-2">
                        <div className="flex-shrink-0 backdrop-blur-lg bg-white/60 border border-white/40 rounded-xl px-4 py-3 text-sm font-semibold text-gray-700 shadow-sm">
                          +91
                        </div>
                        <input
                          type="tel"
                          id="mobile"
                          value={mobileNumber}
                          onChange={(e) => {
                            const val = e.target.value.replace(/\D/g, '').slice(0, 10);
                            setMobileNumber(val);
                          }}
                          className="backdrop-blur-lg bg-white/60 border border-white/40 text-gray-900 text-base rounded-xl focus:ring-2 focus:ring-cyan-500 focus:border-cyan-500 block w-full px-4 py-3 placeholder-gray-500 shadow-sm transition-all"
                          placeholder="Enter 10-digit number"
                          pattern="[0-9]{10}"
                          maxLength={10}
                          required
                          autoFocus
                        />
                      </div>
                    </div>
                  ) : (
                    <div>
                      <label htmlFor="otp" className="block text-sm font-semibold text-gray-700 mb-2">
                        Enter OTP
                      </label>
                      <input
                        type="text"
                        id="otp"
                        value={otp}
                        onChange={(e) => {
                           const val = e.target.value.replace(/\D/g, '').slice(0, 6);
                           setOtp(val);
                        }}
                        className="backdrop-blur-lg bg-white/60 border border-white/40 text-gray-900 text-2xl text-center tracking-widest rounded-xl focus:ring-2 focus:ring-cyan-500 focus:border-cyan-500 block w-full px-4 py-3 placeholder-gray-500 shadow-sm transition-all font-bold"
                        placeholder="XXXXXX"
                        maxLength={6}
                        required
                        autoFocus
                      />
                      <div className="flex justify-between mt-2">
                        <span className="text-xs text-gray-500">Sent to +91 {mobileNumber}</span>
                        <button type="button" onClick={() => setOtpSent(false)} className="text-xs text-cyan-600 hover:underline">Change Number</button>
                      </div>
                    </div>
                  )}

                  <motion.button
                    type="submit"
                    whileHover={{ scale: 1.02, y: -2 }}
                    whileTap={{ scale: 0.98 }}
                    disabled={loading}
                    className={`w-full bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-700 hover:to-blue-700 text-white font-bold py-4 px-6 rounded-xl shadow-lg hover:shadow-xl transition-all flex items-center justify-center gap-2 ${loading ? 'opacity-70 cursor-not-allowed' : ''}`}
                  >
                    {loading ? 'Processing...' : (otpSent ? 'Verify & Start' : 'Get OTP & Continue')}
                    {!loading && <ArrowRight className="w-5 h-5" />}
                  </motion.button>

                  {!otpSent && (
                    <p className="text-xs text-center text-gray-500">
                      By continuing, you agree to receive SMS notifications
                    </p>
                  )}
                  {otpSent && (
                     <p className="text-xs text-center text-gray-500">
                      Test OTP: <strong>246802</strong>
                    </p>
                  )}
                </form>
              </>
            )}
          </div>
        </div>
      </Modal>
    </div>
  );
};

export default HomeScreenModern;
