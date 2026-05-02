import React from 'react';
import { motion } from 'framer-motion';
import { Check, X, Star, Shield, Clock, Users, Mail, RefreshCcw, FileText, AlertCircle } from 'lucide-react';
import { useAuth } from '../../../context/AuthContext';
import { PAYMENT_PRICING } from '../../../utils/constants';

const PricingPage = ({ onBack, onUpgrade }) => {
  const { isSubscribed } = useAuth();

  const features = [
    {
      name: 'AI-Powered Policy Advice',
      free: 'Not Available',
      premium: 'Personalized recommendations',
      freeIcon: <X className="w-5 h-5 text-red-500" />,
      premiumIcon: <Check className="w-5 h-5 text-cyan-500" />
    },
    {
      name: 'View Policy Details',
      free: 'Available',
      premium: 'Available',
      freeIcon: <Check className="w-5 h-5 text-green-500" />,
      premiumIcon: <Check className="w-5 h-5 text-cyan-500" />
    },
    {
      name: 'Compare Multiple Policies',
      free: 'Not Available',
      premium: 'Compare up to 5 policies',
      freeIcon: <X className="w-5 h-5 text-red-500" />,
      premiumIcon: <Check className="w-5 h-5 text-cyan-500" />
    },
    {
      name: 'Policy Analysis',
      free: 'Basic',
      premium: 'Advanced with insights',
      freeIcon: <Check className="w-5 h-5 text-green-500" />,
      premiumIcon: <Check className="w-5 h-5 text-cyan-500" />
    },
    {
      name: 'Customer Support',
      free: 'Email support',
      premium: 'Priority support',
      freeIcon: <Check className="w-5 h-5 text-green-500" />,
      premiumIcon: <Check className="w-5 h-5 text-cyan-500" />
    }
  ];

  return (
    <div className="min-h-screen bg-gradient-to-br from-cyan-50 via-white to-blue-50 relative overflow-hidden">
      {/* Decorative Elements */}
      <div className="absolute top-0 left-0 w-96 h-96 bg-cyan-200/20 rounded-full blur-3xl -translate-x-1/2 -translate-y-1/2" />
      <div className="absolute bottom-0 right-0 w-96 h-96 bg-blue-200/20 rounded-full blur-3xl translate-x-1/2 translate-y-1/2" />

      <div className="relative z-10 container mx-auto px-4 py-4 pt-16">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="text-center mb-6"
        >
          <h1 className="text-3xl md:text-4xl font-bold bg-gradient-to-r from-cyan-600 to-blue-600 bg-clip-text text-transparent mb-2">
            Choose Your Plan
          </h1>
          <p className="text-base text-gray-600 max-w-2xl mx-auto">
            Get the most out of Polysee with our Premium plan.
          </p>
        </motion.div>

        {/* Pricing Card - Premium Only */}
        <div className="max-w-md mx-auto mb-6">
          {/* Premium Plan */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
            className="bg-gradient-to-br from-cyan-50 to-blue-50 rounded-2xl shadow-xl p-5 sm:p-6 relative border-2 border-cyan-500"
          >
            <div className="absolute -top-3 left-1/2 -translate-x-1/2">
              <span className="bg-gradient-to-r from-cyan-500 to-blue-500 text-white px-3 py-1 rounded-full text-xs font-bold flex items-center">
                <Star className="w-3 h-3 mr-1" />
                RECOMMENDED
              </span>
            </div>

            <div className="mb-4">
              <h2 className="text-xl font-bold text-gray-900 mb-1">Premium Plan</h2>
              <div className="flex items-baseline">
                <span className="text-4xl font-bold bg-gradient-to-r from-cyan-600 to-blue-600 bg-clip-text text-transparent">₹{PAYMENT_PRICING.premium.price}</span>
                <span className="text-gray-500 ml-2 text-sm">/month</span>
              </div>
            </div>

            <ul className="space-y-2 mb-4">
              {features.map((feature, index) => (
                <li key={index} className="flex items-start">
                  {feature.premiumIcon}
                  <div className="ml-2">
                    <p className="font-medium text-gray-900 text-sm">{feature.name}</p>
                    <p className="text-xs text-gray-600">{feature.premium}</p>
                  </div>
                </li>
              ))}
            </ul>

            <p className="text-center text-xs text-gray-600 mb-3">
              By upgrading, you agree to our{' '}
              <a
                href="#terms-section"
                className="text-cyan-600 hover:text-cyan-700 underline font-medium"
              >
                Terms and Conditions
              </a>
            </p>

            <button
              onClick={onUpgrade}
              className="w-full py-2.5 px-4 bg-gradient-to-r from-cyan-500 to-blue-500 rounded-xl font-semibold text-white hover:from-cyan-600 hover:to-blue-600 transition-all transform hover:scale-105 shadow-lg text-sm"
              disabled={isSubscribed}
            >
              {isSubscribed ? '✓ Current Plan' : 'Upgrade to Premium'}
            </button>
          </motion.div>
        </div>

        {/* Additional Benefits Section */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3 }}
          className="bg-white rounded-2xl shadow-lg p-8 max-w-5xl mx-auto"
        >
          <h3 className="text-2xl font-bold text-center mb-8 text-gray-900">
            Why Choose Premium?
          </h3>

          <div className="grid md:grid-cols-3 gap-8">
            <div className="text-center">
              <div className="w-16 h-16 bg-cyan-100 rounded-full flex items-center justify-center mx-auto mb-4">
                <Shield className="w-8 h-8 text-cyan-600" />
              </div>
              <h4 className="font-semibold text-gray-900 mb-2">Smart Comparisons</h4>
              <p className="text-gray-600 text-sm">
                Compare multiple policies side-by-side with AI-powered insights
              </p>
            </div>

            <div className="text-center">
              <div className="w-16 h-16 bg-blue-100 rounded-full flex items-center justify-center mx-auto mb-4">
                <Clock className="w-8 h-8 text-blue-600" />
              </div>
              <h4 className="font-semibold text-gray-900 mb-2">Save Time</h4>
              <p className="text-gray-600 text-sm">
                Get instant answers to all your insurance questions
              </p>
            </div>

            <div className="text-center">
              <div className="w-16 h-16 bg-purple-100 rounded-full flex items-center justify-center mx-auto mb-4">
                <Users className="w-8 h-8 text-purple-600" />
              </div>
              <h4 className="font-semibold text-gray-900 mb-2">Priority Support</h4>
              <p className="text-gray-600 text-sm">
                Get help from our expert team whenever you need it
              </p>
            </div>
          </div>
        </motion.div>

        {/* Secure Payment */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.5 }}
          className="text-center mt-8 mb-12"
        >
          <p className="text-gray-600">
            Secure payment via Razorpay
          </p>
        </motion.div>

        {/* Cancellations and Refund Policy Section */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.6 }}
          className="backdrop-blur-xl bg-gradient-to-br from-white/80 to-cyan-50/50 border border-gray-200 rounded-2xl shadow-lg p-6 sm:p-8 max-w-4xl mx-auto mb-8 relative overflow-hidden"
        >
          <div className="absolute top-0 right-0 w-32 h-32 bg-cyan-400/10 rounded-full blur-2xl" />
          <div className="absolute bottom-0 left-0 w-24 h-24 bg-purple-400/10 rounded-full blur-2xl" />

          <div className="relative z-10">
            <div className="flex items-center gap-3 mb-6">
              <div className="p-3 rounded-xl bg-gradient-to-br from-cyan-500 to-purple-600">
                <RefreshCcw className="w-5 h-5 text-white" />
              </div>
              <div>
                <h3 className="text-xl font-bold text-gray-800">Cancellations & Refund Policy</h3>
              </div>
            </div>

            <div className="grid md:grid-cols-2 gap-6">
              {/* Policy Info */}
              <div className="bg-amber-50 border border-amber-200 rounded-xl p-5">
                <div className="flex items-start gap-3">
                  <Shield className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" />
                  <p className="text-gray-700 text-sm leading-relaxed">
                    polysee.in offers <span className="text-amber-600 font-semibold">one-time premium access</span>, not recurring subscriptions. No cancellation option once purchased.
                  </p>
                </div>
              </div>

              {/* Refund Exceptions */}
              <div className="bg-white/60 border border-gray-200 rounded-xl p-5">
                <p className="text-gray-700 text-sm mb-3">
                  Payments are <span className="text-red-500 font-medium">non-refundable</span>, except for:
                </p>
                <div className="space-y-2">
                  <div className="flex items-center gap-2">
                    <Check className="w-4 h-4 text-green-600" />
                    <span className="text-gray-600 text-sm">Accidental duplicate transactions</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <Check className="w-4 h-4 text-green-600" />
                    <span className="text-gray-600 text-sm">Technical billing issues with proof</span>
                  </div>
                </div>
              </div>
            </div>

            {/* Refund Process */}
            <div className="mt-6 bg-white/60 border border-gray-200 rounded-xl p-5">
              <p className="text-gray-700 text-sm mb-3">
                <span className="font-semibold">To request a refund:</span> Email{' '}
                <a href="mailto:info@hiperionai.com" className="text-cyan-600 hover:underline">info@hiperionai.com</a> with:
              </p>
              <div className="flex flex-wrap gap-3">
                <span className="inline-flex items-center gap-1 px-3 py-1 bg-cyan-50 border border-cyan-200 rounded-full text-xs text-cyan-700">
                  <span className="w-4 h-4 rounded-full bg-cyan-500 text-white text-xs flex items-center justify-center">1</span>
                  Registered email
                </span>
                <span className="inline-flex items-center gap-1 px-3 py-1 bg-cyan-50 border border-cyan-200 rounded-full text-xs text-cyan-700">
                  <span className="w-4 h-4 rounded-full bg-cyan-500 text-white text-xs flex items-center justify-center">2</span>
                  Payment screenshot
                </span>
                <span className="inline-flex items-center gap-1 px-3 py-1 bg-cyan-50 border border-cyan-200 rounded-full text-xs text-cyan-700">
                  <span className="w-4 h-4 rounded-full bg-cyan-500 text-white text-xs flex items-center justify-center">3</span>
                  Transaction reference
                </span>
              </div>
              <p className="mt-3 text-purple-600 text-sm font-medium">
                Refund requests must be raised within 7 days of purchase.
              </p>
            </div>
          </div>
        </motion.div>

        {/* Terms and Conditions Section */}
        <motion.div
          id="terms-section"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.7 }}
          className="backdrop-blur-xl bg-white/80 border border-gray-200 rounded-2xl shadow-lg p-6 sm:p-8 max-w-4xl mx-auto mb-8"
        >
          <div className="flex items-center gap-3 mb-6">
            <div className="p-3 rounded-xl bg-gradient-to-br from-blue-500 to-cyan-600">
              <FileText className="w-5 h-5 text-white" />
            </div>
            <h3 className="text-xl font-bold text-gray-800">Terms and Conditions</h3>
          </div>

          <div className="space-y-6 text-sm">
            {/* Introduction */}
            <div>
              <h4 className="font-bold text-gray-800 mb-2">Introduction</h4>
              <p className="text-gray-600">
                Welcome to polysee.in, an AI-powered insurance guidance platform. By accessing or using our Service, you agree to these Terms & Conditions.
              </p>
            </div>

            {/* Nature of Service */}
            <div>
              <h4 className="font-bold text-gray-800 mb-2">Nature of Service</h4>
              <ul className="space-y-1 text-gray-600">
                <li className="flex items-start gap-2">
                  <span className="text-cyan-500 mt-1">•</span>
                  We provide AI-generated insurance guidance based on publicly available data.
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-cyan-500 mt-1">•</span>
                  We are not an IRDAI-licensed agent, broker, or web aggregator.
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-cyan-500 mt-1">•</span>
                  We do not sell policies or earn commissions from insurers.
                </li>
              </ul>
            </div>

            {/* User Responsibility */}
            <div>
              <h4 className="font-bold text-gray-800 mb-2">User Responsibility</h4>
              <p className="text-gray-600">
                Users must provide accurate information and assume full responsibility for decisions based on AI insights. We do not guarantee accuracy of premium calculations.
              </p>
            </div>

            {/* Limitation of Liability */}
            <div className="bg-amber-50 border border-amber-200 rounded-xl p-4">
              <div className="flex items-start gap-2">
                <AlertCircle className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" />
                <div>
                  <h4 className="font-bold text-gray-800 mb-1">Limitation of Liability</h4>
                  <p className="text-gray-600 text-sm">
                    polysee.in is not liable for financial loss, claim denial, policy misinterpretation, or service disruptions.
                  </p>
                </div>
              </div>
            </div>

            {/* Data Privacy */}
            <div>
              <h4 className="font-bold text-gray-800 mb-2">Data Privacy</h4>
              <div className="grid sm:grid-cols-2 gap-4">
                <div className="bg-green-50 border border-green-200 rounded-lg p-3">
                  <p className="text-green-800 text-sm font-medium mb-1">We collect:</p>
                  <p className="text-gray-600 text-xs">Email, phone number for access validation, and usage analytics.</p>
                </div>
                <div className="bg-blue-50 border border-blue-200 rounded-lg p-3">
                  <p className="text-blue-800 text-sm font-medium mb-1">We never:</p>
                  <p className="text-gray-600 text-xs">Sell, rent, or share your data with insurers or advertisers.</p>
                </div>
              </div>
            </div>

            {/* Contact & Governing Law */}
            <div className="flex flex-wrap gap-4 pt-4 border-t border-gray-200">
              <div className="flex items-center gap-2 text-gray-600">
                <Mail className="w-4 h-4 text-cyan-600" />
                <span>Contact: </span>
                <a href="mailto:info@hiperionai.com" className="text-cyan-600 hover:underline">info@hiperionai.com</a>
              </div>
              <div className="text-gray-600">
                <span>Governing Law: </span>
                <span className="font-medium">Laws of India</span>
              </div>
            </div>
          </div>
        </motion.div>
      </div>
    </div>
  );
};

export default PricingPage;
