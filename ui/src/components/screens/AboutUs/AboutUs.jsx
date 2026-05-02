import React from 'react';
import { motion } from 'framer-motion';
import { Users, Sparkles, CheckCircle, Mail, MapPin } from 'lucide-react';

const AboutUs = ({ onBack }) => {
  return (
    <div className="relative min-h-screen bg-gradient-to-br from-slate-50 via-cyan-50/30 to-blue-50/30 py-12 px-4 sm:px-6 lg:px-8">
      {/* Background decoration */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute top-20 left-10 w-72 h-72 bg-cyan-200 rounded-full mix-blend-multiply filter blur-xl opacity-20 animate-blob"></div>
        <div className="absolute top-40 right-10 w-72 h-72 bg-purple-200 rounded-full mix-blend-multiply filter blur-xl opacity-20 animate-blob animation-delay-2000"></div>
        <div className="absolute -bottom-8 left-1/2 w-72 h-72 bg-pink-200 rounded-full mix-blend-multiply filter blur-xl opacity-20 animate-blob animation-delay-4000"></div>
      </div>

      <div className="relative z-10 max-w-6xl mx-auto">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
          className="text-center mb-16"
        >
          <h1 className="text-4xl sm:text-5xl lg:text-6xl font-bold mb-4 bg-gradient-to-r from-cyan-600 via-blue-600 to-purple-600 bg-clip-text text-transparent">
            About Polysee
          </h1>
          <p className="text-xl text-gray-600 max-w-3xl mx-auto">
            Your trusted AI companion for navigating the world of insurance
          </p>
        </motion.div>

        {/* Founders & Vision Section */}
        <div className="grid md:grid-cols-2 gap-8 mb-16">
          {/* Our Founders */}
          <motion.div
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.2, duration: 0.6 }}
            className="backdrop-blur-xl bg-white/70 border border-white/20 rounded-2xl p-8 shadow-xl hover:shadow-2xl transition-all duration-300"
          >
            <div className="flex items-center gap-3 mb-4">
              <div className="p-3 bg-gradient-to-br from-orange-500 to-red-600 rounded-xl">
                <Users className="w-6 h-6 text-white" />
              </div>
              <h3 className="text-2xl font-bold text-gray-900">Our Founders</h3>
            </div>
            <p className="text-gray-700 leading-relaxed mb-3">
              Polysee was founded by a team of <strong>IIT and IIM alumni</strong> with over a decade of experience in analytics and technology.
            </p>
            <p className="text-gray-600 leading-relaxed mb-4">
              Having led AI initiatives and worked with global insurers, they saw a recurring problem—people often bought policies they didn't fully understand.
            </p>
            <p className="text-gray-600 leading-relaxed">
              Instead of more sales agents, they built an intelligent guide—powered by data, refined by real user questions, and designed for complete clarity.
            </p>
            <blockquote className="mt-4 pl-4 border-l-4 border-cyan-500 italic text-gray-700">
              "We wanted to bring the power of Generative AI to something that truly matters—your financial protection."
            </blockquote>
          </motion.div>

          {/* Our Vision */}
          <motion.div
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.3, duration: 0.6 }}
            className="backdrop-blur-xl bg-white/70 border border-white/20 rounded-2xl p-8 shadow-xl hover:shadow-2xl transition-all duration-300"
          >
            <div className="flex items-center gap-3 mb-4">
              <div className="p-3 bg-gradient-to-br from-green-500 to-emerald-600 rounded-xl">
                <Sparkles className="w-6 h-6 text-white" />
              </div>
              <h3 className="text-2xl font-bold text-gray-900">Our Vision</h3>
            </div>
            <p className="text-gray-700 text-lg font-semibold leading-relaxed mb-4">
              To become India's most trusted AI insurance companion—helping millions choose protection, not just policies.
            </p>
            <p className="text-gray-600 leading-relaxed mb-4">
              Whether you want to learn, compare, or decide, Polysee ensures your journey is guided by clarity, not confusion.
            </p>
            <div className="space-y-2">
              <div className="flex items-center gap-2">
                <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0" />
                <span className="text-gray-700">Ask any question about your current policy</span>
              </div>
              <div className="flex items-center gap-2">
                <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0" />
                <span className="text-gray-700">Compare health insurance plans instantly</span>
              </div>
              <div className="flex items-center gap-2">
                <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0" />
                <span className="text-gray-700">Understand features like copayment, CSR, waiting period</span>
              </div>
            </div>
          </motion.div>
        </div>

        {/* Contact Us Section */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4, duration: 0.6 }}
          className="backdrop-blur-xl bg-gradient-to-br from-white/80 to-cyan-50/80 border border-white/50 rounded-2xl shadow-xl p-8 max-w-2xl mx-auto mb-12 relative overflow-hidden"
        >
          {/* Decorative gradient orbs */}
          <div className="absolute top-0 right-0 w-32 h-32 bg-cyan-400/20 rounded-full blur-2xl" />
          <div className="absolute bottom-0 left-0 w-24 h-24 bg-purple-400/20 rounded-full blur-2xl" />

          <h3 className="text-xl font-bold text-center mb-8 text-gray-800 relative z-10">
            Get in Touch
          </h3>

          <div className="grid md:grid-cols-2 gap-6 relative z-10">
            <a
              href="mailto:info@hiperionai.com"
              className="group bg-white/60 backdrop-blur-sm rounded-xl p-5 border border-gray-200 hover:bg-white hover:border-cyan-400 hover:shadow-lg transition-all duration-300"
            >
              <div className="flex items-center mb-3">
                <div className="w-10 h-10 bg-gradient-to-br from-cyan-500 to-blue-500 rounded-lg flex items-center justify-center mr-3 group-hover:scale-110 transition-transform">
                  <Mail className="w-5 h-5 text-white" />
                </div>
                <p className="font-semibold text-gray-800">Email Us</p>
              </div>
              <p className="text-cyan-600 group-hover:text-cyan-700 transition-colors">
                info@hiperionai.com
              </p>
            </a>

            <div className="bg-white/60 backdrop-blur-sm rounded-xl p-5 border border-gray-200">
              <div className="flex items-center mb-3">
                <div className="w-10 h-10 bg-gradient-to-br from-cyan-500 to-blue-500 rounded-lg flex items-center justify-center mr-3">
                  <MapPin className="w-5 h-5 text-white" />
                </div>
                <p className="font-semibold text-gray-800">Visit Us</p>
              </div>
              <p className="text-gray-600 text-sm leading-relaxed">
                IPERIONE AI LABS PVT LTD<br />
                2nd Floor, Plot 24, Opp DLF Gate 3,<br />
                APHB Colony, Gachibowli,<br />
                Telangana - 500032
              </p>
            </div>
          </div>
        </motion.div>

        {/* Powered by HiperionAI */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.5, duration: 0.6 }}
          className="text-center"
        >
          <p className="text-sm text-gray-600 mb-2">Powered by</p>
          <a
            href="https://www.hiperionai.com"
            target="_blank"
            rel="noopener noreferrer"
            className="text-lg font-semibold text-cyan-600 underline hover:text-cyan-700 transition-colors"
          >
            www.hiperionai.com
          </a>
        </motion.div>
      </div>
    </div>
  );
};

export default AboutUs;
