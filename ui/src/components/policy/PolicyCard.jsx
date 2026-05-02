import React, { useState, useMemo } from 'react';
import { motion } from 'framer-motion';
import { Star, FileText, CheckCircle, IndianRupee } from 'lucide-react';
import Button from '../common/Button';
import { getPremiumForPolicy, formatIndianCurrency, formatCoverage } from '../../data/premiumData';
import useResponsive from '../../hooks/useResponsive';

const PolicyCard = ({
  policy,
  onGetAdvice,
  onCompareClick,
  isSelectedForComparison,
  disableCompareButton,
  isPolicyForAdvice,
}) => {
  const [isHovered, setIsHovered] = useState(false);
  const [selectedCoverageIndex, setSelectedCoverageIndex] = useState(0);
  const { isSmallPhone } = useResponsive();

  // Get premium data for this policy
  const premiumData = useMemo(() => {
    return getPremiumForPolicy(policy.company, policy.name);
  }, [policy.company, policy.name]);

  const cardVariants = {
    initial: { opacity: 0, y: 20 },
    animate: { opacity: 1, y: 0 },
    hover: {
      y: -8,
      scale: 1.02,
      transition: { duration: 0.3, ease: 'easeOut' }
    }
  };

  return (
    <motion.div
      variants={cardVariants}
      initial="initial"
      animate="animate"
      whileHover="hover"
      onHoverStart={() => setIsHovered(true)}
      onHoverEnd={() => setIsHovered(false)}
      className={`bg-white rounded-2xl shadow-soft p-4 sm:p-5 border-2 relative overflow-visible group ${
        isPolicyForAdvice
          ? 'border-purple-400 ring-2 ring-purple-100 shadow-glow-purple'
          : isSelectedForComparison
          ? 'border-cyan-400 ring-2 ring-cyan-100 shadow-glow-cyan'
          : 'border-gray-200 hover:border-cyan-300'
      } transition-all duration-300`}
    >
      {/* Background gradient overlay on hover */}
      <div className={`absolute inset-0 bg-gradient-to-br from-cyan-50/0 to-blue-50/0 group-hover:from-cyan-50/50 group-hover:to-blue-50/50 transition-all duration-300 rounded-2xl -z-10`} />

      {/* Featured badge */}
      {isPolicyForAdvice && (
        <motion.div
          initial={{ scale: 0, rotate: -180 }}
          animate={{ scale: 1, rotate: 0 }}
          transition={{ type: 'spring', stiffness: 260, damping: 20 }}
          className="absolute top-3 right-3"
        >
          <div className="bg-gradient-to-r from-purple-500 to-pink-500 rounded-full p-2 shadow-lg">
            <Star className="w-5 h-5 text-white fill-white" />
          </div>
        </motion.div>
      )}

      {/* Selected badge + ❌ cancel */}
{isSelectedForComparison && !isPolicyForAdvice && (
  <>
    {/* ✅ Selected badge */}
    <motion.div
      initial={{ scale: 0 }}
      animate={{ scale: 1 }}
      className="absolute top-3 right-3"
    >
      <div className="bg-gradient-to-r from-cyan-500 to-blue-500 rounded-full p-2 shadow-lg">
        <CheckCircle className="w-5 h-5 text-white fill-white" />
      </div>
    </motion.div>

    {/* 🔥 ❌ Cancel icon */}
    <span
      onClick={(e) => {
        e.stopPropagation(); // IMPORTANT
        onCompareClick(policy); // remove policy
      }}
      className="absolute -top-2 -right-2 bg-white text-red-600 rounded-full w-6 h-6 flex items-center justify-center shadow-lg border-2 border-red-500 hover:bg-red-600 hover:text-white cursor-pointer text-sm font-bold transition-all duration-200 hover:scale-110 z-20"
    >
      ✕
    </span>
  </>
)}

      <div className="flex flex-col sm:flex-row justify-between items-start gap-4">
        {/* Policy Info */}
        <div className="flex-1 space-y-2">
          <div className="flex items-start gap-3">
            <motion.div
              animate={{ rotate: isHovered ? 360 : 0 }}
              transition={{ duration: 0.6 }}
              className="flex-shrink-0"
            >
              <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-cyan-500 to-blue-600 flex items-center justify-center shadow-md">
                <FileText className="w-6 h-6 text-white" />
              </div>
            </motion.div>

            <div className="flex-1">
              <h2 className="text-base sm:text-lg font-bold text-gray-900 mb-1 leading-tight">
                {policy.name}
              </h2>
              <p className="text-gray-600 text-xs sm:text-sm font-medium">
                {policy.company}
              </p>
            </div>
          </div>

          <p className="text-gray-700 text-xs sm:text-sm leading-relaxed">
            {policy.shortDescription}
          </p>

          {/* Premium Calculator Section */}
          {premiumData?.plans?.length > 0 && (
            <div className="mt-3 p-3 bg-gradient-to-r from-emerald-50 to-cyan-50 rounded-xl border border-emerald-100">
              {/* Header */}
              <div className="flex items-center gap-1.5 mb-3">
                <IndianRupee className="w-3.5 h-3.5 text-emerald-600" />
                <span className="text-xs font-semibold text-emerald-700">Premium Calculator</span>
                <span className="text-[10px] text-gray-500 ml-auto">(28yr, no PED)</span>
              </div>

              {/* Two-box layout - stacks on very small screens */}
              <div className={`flex gap-3 ${isSmallPhone ? 'flex-col' : 'flex-row'}`}>
                {/* Box 1: Coverage Dropdown */}
                <div className="flex-1 bg-white rounded-lg p-3 shadow-sm border border-gray-100">
                  <label className="text-[10px] text-gray-500 mb-1 block">Coverage Amount</label>
                  <select
                    value={selectedCoverageIndex}
                    onChange={(e) => setSelectedCoverageIndex(Number(e.target.value))}
                    className="w-full text-sm font-semibold text-gray-800 bg-transparent border-none focus:ring-0 focus:outline-none cursor-pointer min-h-touch"
                  >
                    {premiumData.plans.map((plan, index) => (
                      <option key={index} value={index}>
                        {formatCoverage(plan.coverage)}
                      </option>
                    ))}
                  </select>
                </div>

                {/* Box 2: Premium Display */}
                <div className="flex-1 bg-white rounded-lg p-3 shadow-sm border border-emerald-200">
                  <div className="text-[10px] text-gray-500 mb-1">Premium</div>
                  <div className="text-lg font-bold text-emerald-600">
                    {formatIndianCurrency(premiumData.plans[selectedCoverageIndex]?.monthly)}
                    <span className="text-xs font-normal text-gray-500">/mo</span>
                  </div>
                  <div className="text-xs text-gray-500">
                    {formatIndianCurrency(premiumData.plans[selectedCoverageIndex]?.annual)}/yr
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Action Buttons - always stack on small phones */}
      <motion.div
        className={`flex gap-3 mt-5 ${isSmallPhone ? 'flex-col' : 'flex-col sm:flex-row'}`}
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.2 }}
      >
        <motion.button
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
          onClick={() => onGetAdvice(policy)}
          className={`flex-1 py-3 px-4 rounded-lg text-xs sm:text-sm font-semibold transition-all duration-200 flex items-center justify-center gap-2 min-h-touch touch-manipulation ${
            isPolicyForAdvice
              ? 'bg-gradient-to-r from-purple-500 to-pink-500 text-white shadow-md hover:shadow-lg'
              : 'bg-cyan-50 text-cyan-700 hover:bg-cyan-100 border border-cyan-200'
          }`}
          aria-label={`Get unbiased advice for ${policy.name}`}
        >
          <FileText className="w-4 h-4" />
          Get Advice
        </motion.button>

        <motion.button
          whileHover={{ scale: disableCompareButton && !isSelectedForComparison ? 1 : 1.05 }}
          whileTap={{ scale: disableCompareButton && !isSelectedForComparison ? 1 : 0.95 }}
          onClick={() => onCompareClick(policy)}
          disabled={disableCompareButton && !isSelectedForComparison}
          className={`flex-1 py-3 px-4 rounded-lg text-xs sm:text-sm font-semibold transition-all duration-200 flex items-center justify-center gap-2 min-h-touch touch-manipulation ${
            isSelectedForComparison
              ? 'bg-gradient-to-r from-cyan-500 to-blue-500 text-white shadow-md hover:shadow-lg'
              : disableCompareButton
              ? 'bg-gray-200 text-gray-400 cursor-not-allowed'
              : 'bg-green-50 text-green-700 hover:bg-green-100 border border-green-200'
          }`}
          aria-label={isSelectedForComparison ? 'Selected for comparison' : `Compare ${policy.name}`}
          aria-pressed={isSelectedForComparison}
        >
          {isSelectedForComparison ? (
            <>
              <CheckCircle className="w-4 h-4" />
              Selected
            </>
          ) : (
            <>
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
              </svg>
              Compare
            </>
          )}
        </motion.button>
      </motion.div>
    </motion.div>
  );
};

export default PolicyCard;

