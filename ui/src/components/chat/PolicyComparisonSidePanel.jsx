import React, { useState, useMemo } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { ChevronDown, X, Star, TrendingUp, CheckCircle2, Sparkles, Gift, Shield, Badge as BadgeIcon, IndianRupee } from 'lucide-react';
import * as Tabs from '@radix-ui/react-tabs';
import * as Accordion from '@radix-ui/react-accordion';
import { getPremiumForPolicy, formatIndianCurrency } from '../../data/premiumData';
import useResponsive from '../../hooks/useResponsive';
import useSwipeGesture from '../../hooks/useSwipeGesture';

const PolicyComparisonSidePanel = ({
  policies,
  onClose,
  onSendMessage,
  isSplitView = false,
  onFeatureClick
}) => {
  // State for collapsible sections - start collapsed
  // MUST be called before any early returns (React Hooks rules)
  const [expandedSections, setExpandedSections] = useState({
    must: false,
    good: false,
    addon: false
  });

  // Mobile responsiveness
  const { isMobile, isSmallPhone, width } = useResponsive();
  const isNarrow = width > 0 && width < 500;

  // Format display values: strip "hospitals" suffix, format CSR to 1 decimal
  const formatDisplayValue = (featureName, value) => {
    if (!value || value === '✓' || value === '-') return value;
    if (/hospital network/i.test(featureName)) {
      return value.replace(/\s*hospitals?\s*(across\s+India)?\s*$/i, (_, across) => across ? ` across India` : '').trim();
    }
    if (/claim settlement ratio/i.test(featureName)) {
      const num = parseFloat(value.replace('%', '').trim());
      if (!isNaN(num)) return `${num.toFixed(1)}%`;
    }
    return value;
  };

  // Swipe to close gesture for mobile
  const { handlers: swipeHandlers } = useSwipeGesture({
    onSwipeLeft: () => {
      if (isMobile && onClose) {
        onClose();
      }
    },
    threshold: 80,
    velocityThreshold: 0.4,
  });

  // Helper to get lowest premium for a policy
  const getLowestPremium = (policy) => {
    const premiumData = getPremiumForPolicy(policy.provider || policy.company, policy.name);
    if (premiumData && premiumData.plans && premiumData.plans.length > 0) {
      return Math.min(...premiumData.plans.map(p => p.monthly));
    }
    return Infinity;
  };

  // Sort policies by lowest premium (ascending)
  const sortedPolicies = useMemo(() => {
    if (!policies || policies.length === 0) return [];
    const sorted = [...policies].sort((a, b) => {
      const premiumA = getLowestPremium(a);
      const premiumB = getLowestPremium(b);
      if (premiumA === Infinity && premiumB === Infinity) return 0;
      if (premiumA === Infinity) return 1;
      if (premiumB === Infinity) return -1;
      return premiumA - premiumB;
    });
    return sorted.slice(0, 5);
  }, [policies]);

  // Early return after hooks
  if (!policies || policies.length === 0) return null;
  
  // Toggle section visibility
  const toggleSection = (section) => {
    setExpandedSections(prev => ({
      ...prev,
      [section]: !prev[section]
    }));
  };

  const policiesToDisplay = sortedPolicies; // Already sorted and sliced
  
  // Calculate column widths dynamically based on number of policies
  const getColumnWidths = () => {
    switch(policiesToDisplay.length) {
      case 1:
        // For 1 policy: 50% features, 50% policy
        return { feature: 'w-1/2', policy: 'w-1/2' };
      case 2:
        // For 2 policies: 50% features, 25% each policy
        return { feature: 'w-1/3', policy: 'w-1/4' };
      case 3:
        // For 3 policies: 40% features, 20% each policy
        return { feature: 'w-2/5', policy: 'w-1/5' };
      case 4:
        // For 4 policies: 33% features, 16.5% each policy
        return { feature: 'w-1/3', policy: 'w-1/6' };
      case 5:
        // For 5 policies: 33% features, 13.4% each policy
        return { feature: 'w-1/3', policy: 'w-1/7' };
      default:
        return { feature: 'w-1/2', policy: 'w-1/3' };
    }
  };
  
  const columnWidths = getColumnWidths();
  
  // Helper to get category styling with modern icons
  const getCategoryStyle = (category) => {
    const styles = {
      'must': {
        bg: 'bg-gradient-to-r from-green-50 to-emerald-50',
        border: 'border-l-4 border-green-500',
        icon: Shield,
        color: 'text-green-700',
        iconColor: 'text-green-600'
      },
      'good': {
        bg: 'bg-gradient-to-r from-blue-50 to-cyan-50',
        border: 'border-l-4 border-blue-500',
        icon: Sparkles,
        color: 'text-blue-700',
        iconColor: 'text-blue-600'
      },
      'addon': {
        bg: 'bg-gradient-to-r from-amber-50 to-orange-50',
        border: 'border-l-4 border-amber-500',
        icon: Gift,
        color: 'text-amber-700',
        iconColor: 'text-amber-600'
      }
    };
    return styles[category] || { bg: 'bg-white', border: '', icon: Shield, color: 'text-gray-700', iconColor: 'text-gray-600' };
  };
  
  // Function to render a row for a common feature with animations
  const renderFeatureRow = (featureName, renderValue) => (
    <motion.tr
      initial={{ opacity: 0, x: -20 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ duration: 0.3 }}
      className="border-t-2 border-gray-300 hover:bg-gray-50 transition-all duration-200"
    >
      <td className={`py-3 sm:py-4 px-3 sm:px-4 text-gray-700 ${isNarrow ? 'text-[10px]' : 'text-xs sm:text-sm'} sticky left-0 bg-white z-[2] ${columnWidths.feature} font-medium border-r-2 border-gray-300`}>
        <motion.button
          whileHover={{ scale: 1.05, x: 5 }}
          whileTap={{ scale: 0.95 }}
          onClick={() => onFeatureClick(featureName)}
          className={`inline-flex items-center gap-2 ${isNarrow ? 'px-1.5 py-1' : 'px-3 py-1.5'} rounded-lg hover:bg-cyan-50 hover:text-cyan-700 transition-all duration-200 group`}
        >
          <span className="group-hover:font-semibold">{featureName}</span>
        </motion.button>
      </td>
      {policiesToDisplay.map((policy, index) => (
        <motion.td
          key={policy.id}
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: index * 0.05 }}
          className={`py-3 sm:py-4 px-2 sm:px-4 border-l-2 border-gray-300 text-center ${isNarrow ? 'text-[10px]' : 'text-xs sm:text-sm'} ${columnWidths.policy}`}
        >
          <div className="font-medium text-gray-800">
            {renderValue(policy, index)}
          </div>
        </motion.td>
      ))}
    </motion.tr>
  );
  
  // Function to render a row for a list feature with category styling
  const renderListFeatureRow = (featureName, allItems, itemProperty, category) => {
    const style = getCategoryStyle(category);
    const isExpanded = expandedSections[category];
    const IconComponent = style.icon;

    return (
    <>
      {/* Section Header with Icon and Color - Clickable to toggle */}
      <motion.tr
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        className="border-t-4 border-gray-300"
      >
        <motion.td
          colSpan={policiesToDisplay.length + 1}
          whileHover={{ scale: 1.01 }}
          className={`py-4 sm:py-5 px-3 sm:px-4 text-sm sm:text-base sticky left-0 z-[2] ${columnWidths.feature}
                      ${style.bg} ${style.border} font-bold ${style.color} cursor-pointer shadow-sm`}
          onClick={() => toggleSection(category)}
        >
          <div className="flex items-center gap-3 justify-between">
            <div className="flex items-center gap-3">
              <motion.div
                animate={{ rotate: isExpanded ? 360 : 0 }}
                transition={{ duration: 0.5 }}
                className={`p-2 rounded-lg bg-white shadow-sm ${style.iconColor}`}
              >
                <IconComponent className="w-5 h-5" />
              </motion.div>
              <span className="text-base sm:text-lg">{featureName}</span>
              <span className="text-xs bg-white/80 px-2 py-1 rounded-full font-normal">
                {allItems.length} items
              </span>
            </div>
            <motion.div
              animate={{ rotate: isExpanded ? 180 : 0 }}
              transition={{ duration: 0.3 }}
            >
              <ChevronDown className="w-5 h-5" />
            </motion.div>
          </div>
        </motion.td>
      </motion.tr>
      <AnimatePresence>
        {isExpanded && allItems.map((item, itemIndex) => {
          // Extract just the feature name (before the colon) for the first column
          const featureNameOnly = item.includes(':') ? item.substring(0, item.indexOf(':')).trim() : item;

          return (
            <motion.tr
              key={`${featureName.toLowerCase()}-${itemIndex}`}
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              transition={{ duration: 0.2, delay: itemIndex * 0.03 }}
              className="border-t border-gray-200 hover:bg-white transition-all"
            >
              <td className={`py-3 sm:py-3 px-3 sm:px-4 text-gray-700 ${isNarrow ? 'text-[10px]' : 'text-xs sm:text-sm'} sticky left-0 z-[2] ${columnWidths.feature} ${style.bg} border-r-2 border-gray-300`}>
                <motion.button
                  whileHover={{ scale: 1.03, x: 5 }}
                  whileTap={{ scale: 0.97 }}
                  onClick={() => onFeatureClick(featureNameOnly)}
                  className={`inline-flex items-center gap-2 ${isNarrow ? 'px-1.5 py-1' : 'px-3 py-1.5'} rounded-lg hover:bg-white hover:shadow-sm hover:text-cyan-700 transition-all duration-200 group`}
                >
                  <CheckCircle2 className="w-3 h-3 opacity-0 group-hover:opacity-100 transition-opacity flex-shrink-0" />
                  <span className="group-hover:font-medium">{featureNameOnly}</span>
                </motion.button>
              </td>
              {policiesToDisplay.map((policy, policyIndex) => {
                // Support both old and new property naming
                const propertyMap = {
                  'mustHave': 'benefits',
                  'goodToHave': 'exclusions',
                  'addOns': 'eligibility'
                };
                const items = policy[itemProperty] || policy[propertyMap[itemProperty]] || [];

                // Find the matching item and extract its value
                const matchingItem = items.find(i => i.startsWith(item + ':') || i === item);
                let displayValue = '-';
                let hasValue = false;

                if (matchingItem) {
                  hasValue = true;
                  // Extract value after the colon if it exists (e.g., "Room Rent: Single AC Room")
                  const colonIndex = matchingItem.indexOf(':');
                  if (colonIndex !== -1) {
                    displayValue = matchingItem.substring(colonIndex + 1).trim();
                  } else {
                    displayValue = '✓'; // Show tick mark if no value (just feature name)
                  }
                }

                // Apply formatting (strip "hospitals", format CSR to 1 decimal)
                displayValue = formatDisplayValue(featureNameOnly, displayValue);

                return (
                  <motion.td
                    key={policy.id}
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ delay: policyIndex * 0.05 }}
                    className={`py-3 sm:py-3 px-2 sm:px-4 border-l-2 border-gray-300 ${isNarrow ? 'text-[10px]' : 'text-xs sm:text-sm'} ${columnWidths.policy} ${style.bg}`}
                  >
                    <div className={`${hasValue ? 'text-gray-800 font-medium' : 'text-gray-400'} text-center`}>
                      {hasValue && displayValue === '✓' ? (
                        <CheckCircle2 className="w-4 h-4 text-green-600 mx-auto" />
                      ) : (
                        displayValue
                      )}
                    </div>
                  </motion.td>
                );
              })}
            </motion.tr>
          );
        })}
      </AnimatePresence>
    </>
    );
  };
  
  // Helper function to extract feature name (before colon) or return full string
  const extractFeatureName = (featureString) => {
    if (!featureString) return '';
    const colonIndex = featureString.indexOf(':');
    return colonIndex !== -1 ? featureString.substring(0, colonIndex).trim() : featureString.trim();
  };

  // Function to render a large card for feature categories (Must Have, Good To Have, Add On)
  const renderCategoryCard = (categoryName, allItems, itemProperty, category) => {
    const style = getCategoryStyle(category);
    const isExpanded = expandedSections[category];
    const IconComponent = style.icon;

    return (
      <motion.div
        key={category}
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.3 }}
        className="mb-4"
      >
        {/* Card Header - Clickable to toggle */}
        <motion.div
          whileHover={{ scale: 1.01 }}
          whileTap={{ scale: 0.99 }}
          onClick={() => toggleSection(category)}
          className={`${style.bg} ${style.border} rounded-t-xl ${isNarrow ? 'p-4' : 'p-8'} cursor-pointer shadow-md hover:shadow-lg transition-all duration-200 ${isNarrow ? 'min-h-[80px]' : 'min-h-[120px]'}`}
        >
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-5">
              <motion.div
                animate={{ rotate: isExpanded ? 360 : 0 }}
                transition={{ duration: 0.5 }}
                className={`p-4 rounded-xl bg-white shadow-md ${style.iconColor}`}
              >
                <IconComponent className="w-8 h-8" />
              </motion.div>
              <div>
                <h3 className={`${isNarrow ? 'text-lg' : 'text-2xl'} font-bold ${style.color}`}>{categoryName}</h3>
                <p className={`${isNarrow ? 'text-xs' : 'text-base'} text-gray-600 mt-1`}>{allItems.length} features available</p>
              </div>
            </div>
            <motion.div
              animate={{ rotate: isExpanded ? 180 : 0 }}
              transition={{ duration: 0.3 }}
            >
              <ChevronDown className={`w-7 h-7 ${style.color}`} />
            </motion.div>
          </div>
        </motion.div>

        {/* Card Body - Features List */}
        <AnimatePresence>
          {isExpanded && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              transition={{ duration: 0.3 }}
              className={`${style.bg} rounded-b-xl border-t-0 ${style.border} p-6 space-y-4 shadow-md`}
            >
              {allItems.map((item, itemIndex) => {
                const featureNameOnly = item.includes(':') ? item.substring(0, item.indexOf(':')).trim() : item;

                // Get values for all policies for this feature
                const policyValues = policiesToDisplay.map((policy) => {
                  const propertyMap = {
                    'mustHave': 'benefits',
                    'goodToHave': 'exclusions',
                    'addOns': 'eligibility'
                  };
                  const items = policy[itemProperty] || policy[propertyMap[itemProperty]] || [];
                  const matchingItem = items.find(i => i.startsWith(item + ':') || i === item);

                  if (!matchingItem) return { policy, hasValue: false, value: '-' };

                  const colonIndex = matchingItem.indexOf(':');
                  const value = colonIndex !== -1
                    ? matchingItem.substring(colonIndex + 1).trim()
                    : '✓';

                  return { policy, hasValue: true, value };
                });

                return (
                  <motion.button
                    key={`${category}-${itemIndex}`}
                    initial={{ opacity: 0, x: -20 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: itemIndex * 0.05, duration: 0.3 }}
                    whileHover={{ scale: 1.02, x: 5 }}
                    whileTap={{ scale: 0.98 }}
                    onClick={() => onFeatureClick(featureNameOnly)}
                    className={`w-full text-left ${isNarrow ? 'p-3' : 'p-6'} bg-white hover:bg-gradient-to-r hover:from-white hover:to-gray-50 rounded-xl transition-all duration-200 group shadow-sm hover:shadow-md border-2 border-gray-200 hover:border-gray-300 ${isNarrow ? 'min-h-[60px]' : 'min-h-[100px]'}`}
                  >
                    <div className="flex items-start justify-between gap-4">
                      <div className="flex-grow">
                        <div className="flex items-center gap-3 mb-4">
                          <CheckCircle2 className="w-6 h-6 text-gray-400 group-hover:text-cyan-600 transition-colors" />
                          <span className={`${isNarrow ? 'text-sm' : 'text-lg'} font-semibold text-gray-800 group-hover:text-cyan-700`}>
                            {featureNameOnly}
                          </span>
                        </div>

                        {/* Policy Values Grid */}
                        <div className={`${isNarrow ? 'space-y-2 pl-6' : 'space-y-3 pl-9'}`}>
                          {policyValues.map((pv, idx) => {
                            const formattedVal = formatDisplayValue(featureNameOnly, pv.value);
                            return (
                              <div key={idx} className={`flex items-center gap-3 ${isNarrow ? 'text-xs' : 'text-base'}`}>
                                <span className={`font-medium text-gray-600 ${isNarrow ? 'min-w-[80px]' : 'min-w-[120px]'}`}>
                                  {policiesToDisplay.length > 1 ? `Policy ${idx + 1}:` : 'Value:'}
                                </span>
                                <span className={`${pv.hasValue ? 'text-gray-800 font-medium' : 'text-gray-400'}`}>
                                  {formattedVal === '✓' ? (
                                    <CheckCircle2 className="w-5 h-5 text-green-600 inline" />
                                  ) : (
                                    formattedVal
                                  )}
                                </span>
                              </div>
                            );
                          })}
                        </div>
                      </div>

                      {/* Chevron Icon */}
                      <ChevronDown className="w-5 h-5 text-gray-400 group-hover:text-cyan-600 transform -rotate-90 opacity-0 group-hover:opacity-100 transition-all flex-shrink-0" />
                    </div>
                  </motion.button>
                );
              })}
            </motion.div>
          )}
        </AnimatePresence>
      </motion.div>
    );
  };
  
  // Collect all unique must-have, good-to-have, and add-ons
  // Extract only feature names (before colon) to avoid duplicates with different values
  // Support both old naming (mustHave/goodToHave/addOns) and new naming (benefits/exclusions/eligibility)
  const allMustHave = [...new Set(
    policiesToDisplay.flatMap(p => (p.mustHave || p.benefits || []).map(extractFeatureName))
  )].filter(f => f).sort();
  
  const allGoodToHave = [...new Set(
    policiesToDisplay.flatMap(p => (p.goodToHave || p.exclusions || []).map(extractFeatureName))
  )].filter(f => f).sort();
  
  const allAddOns = [...new Set(
    policiesToDisplay.flatMap(p => (p.addOns || p.eligibility || []).map(extractFeatureName))
  )].filter(f => f).sort();
  
  // For split view, we don't want fixed positioning
  if (isSplitView) {
    return (
      <motion.div
        {...swipeHandlers}
        initial={{ x: 300, opacity: 0 }}
        animate={{ x: 0, opacity: 1 }}
        exit={{ x: 300, opacity: 0 }}
        transition={{ type: "spring", stiffness: 300, damping: 30 }}
        className="h-full w-full bg-white shadow-xl z-40 flex flex-col border-l border-gray-300 touch-pan-y"
      >
        <div className="p-4 sm:p-5 bg-gradient-to-r from-cyan-50 to-blue-50 border-b-2 border-gray-300 flex justify-between items-center">
          <div className="flex items-center gap-3">
            <motion.div
              animate={{ rotate: [0, 10, -10, 0] }}
              transition={{ duration: 2, repeat: Infinity, repeatDelay: 3 }}
              className="p-2 bg-cyan-100 rounded-lg"
            >
              <TrendingUp className="w-6 h-6 text-cyan-700" />
            </motion.div>
            <div>
              <h3 className="text-lg sm:text-xl font-bold text-gray-800">Policy Comparison</h3>
            </div>
          </div>
          <motion.button
            whileHover={{ scale: 1.1, rotate: 90 }}
            whileTap={{ scale: 0.9 }}
            onClick={(e) => {
              e.preventDefault();
              e.stopPropagation();
              onClose();
            }}
            className="p-2 text-gray-700 hover:bg-gray-200 rounded-lg transition-colors duration-200 min-w-touch min-h-touch flex items-center justify-center touch-manipulation"
            aria-label="Close comparison"
          >
            <X className="h-5 w-5 sm:h-6 sm:w-6" />
          </motion.button>
        </div>
        
        <div className="flex-grow overflow-x-auto pt-0 px-2 sm:px-4 pb-4 thin-scrollbar touch-scroll">
          <table className="min-w-full bg-white border border-gray-300 rounded-lg overflow-hidden">
            <thead>
              <tr className="bg-gradient-to-r from-gray-100 to-gray-200 text-gray-800 text-left text-xs sm:text-sm uppercase tracking-wider sticky top-0 z-10 border-b-2 border-gray-300">
                <th className={`py-3 sm:py-4 px-3 sm:px-4 font-bold ${columnWidths.feature} sticky left-0 bg-gray-100 z-[3] border-r-2 border-gray-300`}>
                  <div className="flex items-center gap-2">
                    <Shield className="w-4 h-4" />
                    Feature
                  </div>
                </th>
                {policiesToDisplay.map((policy, index) => (
                  <motion.th
                    key={policy.id}
                    initial={{ opacity: 0, y: -20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: index * 0.1 }}
                    className={`py-3 sm:py-4 px-2 sm:px-4 border-l-2 border-gray-300 ${columnWidths.policy}`}
                  >
                    {(() => {
                      const premiumData = getPremiumForPolicy(policy.provider || policy.company, policy.name);
                      const lowestPlan = premiumData?.plans?.[0];
                      return (
                        <div className="flex flex-col items-center gap-2">
                          <motion.div
                            whileHover={{ scale: 1.2, rotate: 360 }}
                            className="w-8 h-8 bg-cyan-100 text-cyan-700 text-sm font-bold rounded-full flex items-center justify-center border-2 border-cyan-300"
                          >
                            {index + 1}
                          </motion.div>
                          <div className="text-center">
                            <div className="font-bold text-xs sm:text-sm mb-1 text-gray-800">{policy.name}</div>
                            <div className="text-xs text-gray-600 font-normal">({policy.company})</div>
                            {/* Premium Display */}
                            {lowestPlan && (
                              <div className="flex items-center justify-center gap-0.5 mt-1 bg-green-50 px-2 py-0.5 rounded-full">
                                <IndianRupee className="w-3 h-3 text-green-600" />
                                <span className="text-xs font-semibold text-green-700">{lowestPlan.monthly}/mo</span>
                              </div>
                            )}
                          </div>
                        </div>
                      );
                    })()}
                  </motion.th>
                ))}
              </tr>
            </thead>
          </table>

          {/* Feature Category Cards */}
          <div className="px-2 sm:px-4 space-y-4 mt-6">
            {renderCategoryCard("Must Have", allMustHave, "mustHave", "must")}
            {renderCategoryCard("Good To Have", allGoodToHave, "goodToHave", "good")}
            {renderCategoryCard("Add On", allAddOns, "addOns", "addon")}
          </div>
        </div>

        <div className="p-3 sm:p-4 border-t border-gray-200 flex justify-center">
          {/* Add any action buttons here if needed */}
        </div>
      </motion.div>
    );
  }
  // For mobile view (original behavior)
  return (
    <motion.div
      initial={{ x: "100%", opacity: 0 }}
      animate={{ x: 0, opacity: 1 }}
      exit={{ x: "100%", opacity: 0 }}
      transition={{ type: "spring", stiffness: 300, damping: 30 }}
      className="fixed top-14 sm:top-14 right-0 bottom-0 w-full sm:w-3/4 bg-white shadow-xl z-40 flex flex-col rounded-l-xl sm:rounded-l-xl border-l border-gray-300"
    >
      <div className="p-4 sm:p-5 bg-gradient-to-r from-cyan-50 to-blue-50 border-b-2 border-gray-300 flex justify-between items-center">
        <div className="flex items-center gap-3">
          <motion.div
            animate={{ rotate: [0, 10, -10, 0] }}
            transition={{ duration: 2, repeat: Infinity, repeatDelay: 3 }}
            className="p-2 bg-cyan-100 rounded-lg"
          >
            <TrendingUp className="w-6 h-6 text-cyan-700" />
          </motion.div>
          <div>
            <h3 className="text-lg sm:text-xl font-bold text-gray-800">Policy Comparison</h3>
          </div>
        </div>
        <motion.button
          whileHover={{ scale: 1.1, rotate: 90 }}
          whileTap={{ scale: 0.9 }}
          onClick={(e) => {
            e.preventDefault();
            e.stopPropagation();
            onClose();
          }}
          className="p-2 text-gray-700 hover:bg-gray-200 rounded-lg transition-colors duration-200"
          aria-label="Close comparison"
        >
          <X className="h-5 w-5 sm:h-6 sm:w-6" />
        </motion.button>
      </div>

      <div className="flex-grow overflow-x-auto pt-0 px-2 sm:px-4 pb-4 thin-scrollbar">
        <table className="min-w-full bg-white border border-gray-300 rounded-lg overflow-hidden">
          <thead>
            <tr className="bg-gradient-to-r from-gray-100 to-gray-200 text-gray-800 text-left text-xs sm:text-sm uppercase tracking-wider sticky top-0 z-10 border-b-2 border-gray-300">
              <th className={`py-3 sm:py-4 px-3 sm:px-4 font-bold ${columnWidths.feature} sticky left-0 bg-gray-100 z-[3] border-r-2 border-gray-300`}>
                <div className="flex items-center gap-2">
                  <Shield className="w-4 h-4" />
                  Feature
                </div>
              </th>
              {policiesToDisplay.map((policy, index) => {
                const premiumData = getPremiumForPolicy(policy.provider || policy.company, policy.name);
                const lowestPlan = premiumData?.plans?.[0];

                return (
                  <motion.th
                    key={policy.id}
                    initial={{ opacity: 0, y: -20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: index * 0.1 }}
                    className={`py-3 sm:py-4 px-2 sm:px-4 border-l-2 border-gray-300 ${columnWidths.policy}`}
                  >
                    <div className="flex flex-col items-center gap-2">
                      <motion.div
                        whileHover={{ scale: 1.2, rotate: 360 }}
                        className="w-8 h-8 bg-cyan-100 text-cyan-700 text-sm font-bold rounded-full flex items-center justify-center border-2 border-cyan-300"
                      >
                        {index + 1}
                      </motion.div>
                      <div className="text-center">
                        <div className="font-bold text-xs sm:text-sm mb-1 text-gray-800">{policy.name}</div>
                        <div className="text-xs text-gray-600 font-normal">({policy.company})</div>
                        {/* Premium Display */}
                        {lowestPlan && (
                          <div className="flex items-center justify-center gap-0.5 mt-1 bg-green-50 px-2 py-0.5 rounded-full">
                            <IndianRupee className="w-3 h-3 text-green-600" />
                            <span className="text-xs font-semibold text-green-700">{lowestPlan.monthly}/mo</span>
                          </div>
                        )}
                      </div>
                    </div>
                  </motion.th>
                );
              })}
            </tr>
          </thead>
        </table>

        {/* Feature Category Cards */}
        <div className="px-2 sm:px-4 space-y-4 mt-6 mb-4">
          {renderCategoryCard("Must Have", allMustHave, "mustHave", "must")}
          {renderCategoryCard("Good To Have", allGoodToHave, "goodToHave", "good")}
          {renderCategoryCard("Add On", allAddOns, "addOns", "addon")}
        </div>
      </div>

      <div className="p-3 sm:p-4 border-t-2 border-gray-300 flex justify-center bg-gray-50">
        {/* Add any action buttons here if needed */}
      </div>
    </motion.div>
  );
};

export default PolicyComparisonSidePanel;
