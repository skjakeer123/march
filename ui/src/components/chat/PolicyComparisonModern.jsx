import React, { useMemo, useState } from 'react';
import { motion } from 'framer-motion';
import { Shield, Sparkles, Gift, Check, Minus, IndianRupee } from 'lucide-react';
import * as TabsPrimitive from '@radix-ui/react-tabs';
import { getPremiumForPolicy, formatIndianCurrency } from '../../data/premiumData';
import useResponsive from '../../hooks/useResponsive';

// Color schemes for each category
const categoryStyles = {
  'must-have': {
    tabBg: 'data-[state=active]:bg-green-50',
    tabText: 'data-[state=active]:text-green-700',
    tabBorder: 'data-[state=active]:border-green-500',
    iconColor: 'text-green-600',
    featureText: 'text-green-800',
    rowBg: 'bg-green-50/40',
    rowBgAlt: 'bg-green-50/20',
    activeBg: 'bg-green-100',
    Icon: Shield,
    label: 'Must Have',
    property: 'mustHave',
  },
  'good-to-have': {
    tabBg: 'data-[state=active]:bg-blue-50',
    tabText: 'data-[state=active]:text-blue-700',
    tabBorder: 'data-[state=active]:border-blue-500',
    iconColor: 'text-blue-600',
    featureText: 'text-blue-800',
    rowBg: 'bg-blue-50/40',
    rowBgAlt: 'bg-blue-50/20',
    activeBg: 'bg-blue-100',
    Icon: Sparkles,
    label: 'Good to Have',
    property: 'goodToHave',
  },
  'add-ons': {
    tabBg: 'data-[state=active]:bg-amber-50',
    tabText: 'data-[state=active]:text-amber-700',
    tabBorder: 'data-[state=active]:border-amber-500',
    iconColor: 'text-amber-600',
    featureText: 'text-amber-800',
    rowBg: 'bg-amber-50/40',
    rowBgAlt: 'bg-amber-50/20',
    activeBg: 'bg-amber-100',
    Icon: Gift,
    label: 'Add Ons',
    property: 'addOns',
  },
};

const PolicyComparisonModern = ({
  policies,
  onClose,
  onSendMessage,
  isSplitView = false,
  onFeatureClick
}) => {
  const { isMobile, width } = useResponsive();
  const isNarrow = width > 0 && width < 500;
  const [activeFeature, setActiveFeature] = useState(null);
  const [activeTab, setActiveTab] = useState('must-have');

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

  if (!policies || policies.length === 0) return null;

  const policiesToDisplay = sortedPolicies;

  const extractFeatureName = (featureString) => {
    if (!featureString) return '';
    const colonIndex = featureString.indexOf(':');
    return colonIndex !== -1 ? featureString.substring(0, colonIndex).trim() : featureString.trim();
  };

  const allMustHave = [...new Set(
    policiesToDisplay.flatMap(p => (p.mustHave || p.benefits || []).map(extractFeatureName))
  )].filter(f => f).sort();

  const allGoodToHave = [...new Set(
    policiesToDisplay.flatMap(p => (p.goodToHave || p.exclusions || []).map(extractFeatureName))
  )].filter(f => f).sort();

  const allAddOns = [...new Set(
    policiesToDisplay.flatMap(p => (p.addOns || p.eligibility || []).map(extractFeatureName))
  )].filter(f => f).sort();

  const getFeatureValue = (policy, featureName, propertyName) => {
    const propertyMap = {
      'mustHave': 'benefits',
      'goodToHave': 'exclusions',
      'addOns': 'eligibility'
    };
    const items = policy[propertyName] || policy[propertyMap[propertyName]] || [];
    const matchingItem = items.find(i => i.startsWith(featureName + ':') || i === featureName);

    if (!matchingItem) return { hasValue: false, value: '-' };

    const colonIndex = matchingItem.indexOf(':');
    const value = colonIndex !== -1 ? matchingItem.substring(colonIndex + 1).trim() : '✓';
    return { hasValue: true, value };
  };

  // Get the current tab's style
  const currentStyle = categoryStyles[activeTab];

  // Render feature row with the active tab's color scheme
  const renderFeatureItem = (featureName, propertyName, index) => {
    const policyValues = policiesToDisplay.map(policy => ({
      policy,
      ...getFeatureValue(policy, featureName, propertyName)
    }));

    const featureKey = `${activeTab}-${featureName}`;
    const isActive = activeFeature === featureKey;
    const rowBg = isActive ? currentStyle.activeBg : (index % 2 === 0 ? currentStyle.rowBg : currentStyle.rowBgAlt);

    return (
      <div
        key={`${featureName}-${index}`}
        className={`border-b border-gray-100 last:border-b-0 ${rowBg} transition-colors duration-200`}
      >
        <div
          className="group w-full hover:bg-gray-50/50 transition-colors cursor-pointer"
          onClick={() => {
            setActiveFeature(featureKey);
            if (onFeatureClick) {
              onFeatureClick(featureName);
            }
          }}
        >
          <div className="flex items-center py-2.5 px-4">
            {/* Feature Name Column */}
            <div className={`flex items-center w-1/3 ${isNarrow ? 'min-w-[120px]' : 'min-w-[200px]'}`}>
              <span className={`${isNarrow ? 'text-xs' : 'text-sm'} font-semibold ${currentStyle.featureText} transition-colors text-left leading-tight`}>
                {featureName}
              </span>
            </div>

            {/* Policy Value Columns */}
            <div className="flex-1 flex items-center justify-around">
              {policyValues.map((pv, idx) => {
                const displayVal = formatDisplayValue(featureName, pv.value);
                return (
                  <div key={idx} className={`flex items-center justify-center ${isNarrow ? 'min-w-[50px]' : 'min-w-[80px]'}`}>
                    {pv.hasValue ? (
                      displayVal === '✓' ? (
                        <div className="inline-flex items-center justify-center w-6 h-6 rounded-full bg-green-100">
                          <Check className="w-3.5 h-3.5 text-green-600" />
                        </div>
                      ) : (
                        <span className={`${isNarrow ? 'text-[10px] max-w-[70px]' : 'text-sm max-w-[100px]'} text-gray-700 font-medium truncate`} title={displayVal}>
                          {displayVal}
                        </span>
                      )
                    ) : (
                      <div className="inline-flex items-center justify-center w-6 h-6 rounded-full bg-gray-100">
                        <Minus className="w-3.5 h-3.5 text-gray-400" />
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </div>
    );
  };

  const containerClasses = isSplitView
    ? "h-full w-full bg-white flex flex-col border-l border-gray-300"
    : "fixed top-14 sm:top-14 right-0 bottom-0 w-full sm:w-3/4 bg-white shadow-xl z-40 flex flex-col rounded-l-xl border-l border-gray-300";

  return (
    <motion.div
      initial={{ x: isSplitView ? 300 : "100%", opacity: 0 }}
      animate={{ x: 0, opacity: 1 }}
      exit={{ x: isSplitView ? 300 : "100%", opacity: 0 }}
      transition={{ type: "spring", stiffness: 300, damping: 30 }}
      className={containerClasses}
    >
      {/* Header */}
      <div className="relative p-4 sm:p-5 bg-gradient-to-r from-cyan-600 to-blue-600 border-b border-gray-300">
        <div>
          <h3 className="text-lg sm:text-xl font-bold text-white">Policy Comparison</h3>
          <p className="text-xs sm:text-sm text-cyan-50 mt-1">
            Comparing {policiesToDisplay.length} {policiesToDisplay.length === 1 ? 'policy' : 'policies'}
          </p>
        </div>
        <motion.button
          whileHover={{ scale: 1.1, rotate: 90 }}
          whileTap={{ scale: 0.9 }}
          onClick={(e) => {
            e.preventDefault();
            e.stopPropagation();
            onClose();
          }}
          className="absolute top-3 right-3 p-2 text-white hover:bg-white/20 rounded-lg transition-colors duration-200"
          aria-label="Close comparison"
        >
          <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5 sm:h-6 sm:w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
          </svg>
        </motion.button>
      </div>

      {/* Tabs + Content */}
      <div className="flex-grow overflow-y-auto">
        <TabsPrimitive.Root
          defaultValue="must-have"
          value={activeTab}
          onValueChange={(val) => { setActiveTab(val); setActiveFeature(null); }}
          className="h-full flex flex-col"
        >
          {/* Tab List - color-coded */}
          <TabsPrimitive.List className="flex border-b border-gray-200 bg-white sticky top-0 z-20">
            {Object.entries(categoryStyles).map(([tabValue, style]) => {
              const Icon = style.Icon;
              return (
                <TabsPrimitive.Trigger
                  key={tabValue}
                  value={tabValue}
                  className={`flex-1 px-2 sm:px-4 py-2.5 text-xs sm:text-sm font-semibold text-gray-500 whitespace-nowrap
                    hover:text-gray-700 hover:bg-gray-50
                    ${style.tabBg} ${style.tabText}
                    data-[state=active]:border-b-[3px] ${style.tabBorder}
                    transition-all duration-150`}
                >
                  <div className="flex items-center justify-center gap-1.5">
                    <Icon className={`w-3.5 h-3.5 flex-shrink-0 ${activeTab === tabValue ? style.iconColor : 'text-gray-400'}`} />
                    <span>{style.label}</span>
                  </div>
                </TabsPrimitive.Trigger>
              );
            })}
          </TabsPrimitive.List>

          {/* Policy Headers - sticky below tabs */}
          <div className="px-4 py-3 bg-gray-50 border-b border-gray-300 sticky top-[42px] z-10">
            <div className="flex items-center">
              <div className={`w-1/3 ${isNarrow ? 'min-w-[120px]' : 'min-w-[200px]'} px-4`}>
                <span className={`${isNarrow ? 'text-[10px]' : 'text-xs'} font-bold text-gray-600 uppercase tracking-wide`}>Feature</span>
              </div>
              <div className="flex-1 flex items-center justify-around">
                {policiesToDisplay.map((policy, idx) => {
                  const premiumData = getPremiumForPolicy(policy.provider || policy.company, policy.name);
                  const lowestPlan = premiumData?.plans?.[0];
                  return (
                    <div key={policy.id} className={`flex flex-col items-center ${isNarrow ? 'min-w-[50px]' : 'min-w-[80px]'}`}>
                      <div className={`${isNarrow ? 'text-[10px] max-w-[70px]' : 'text-xs max-w-[120px]'} font-semibold text-gray-700 text-center leading-tight`} title={policy.name}>
                        {policy.name}
                      </div>
                      {lowestPlan && (
                        <div className="flex items-center gap-0.5 mt-1 bg-green-50 px-1.5 py-0.5 rounded-full">
                          <IndianRupee className={`${isNarrow ? 'w-2.5 h-2.5' : 'w-3 h-3'} text-green-600`} />
                          <span className={`${isNarrow ? 'text-[9px]' : 'text-xs'} font-semibold text-green-700`}>{lowestPlan.monthly}/mo</span>
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          </div>

          {/* Tab Content - Must Have */}
          <TabsPrimitive.Content value="must-have" className="flex-grow overflow-y-auto">
            <div className="bg-white">
              {allMustHave.map((feature, index) => renderFeatureItem(feature, 'mustHave', index))}
            </div>
          </TabsPrimitive.Content>

          {/* Tab Content - Good to Have */}
          <TabsPrimitive.Content value="good-to-have" className="flex-grow overflow-y-auto">
            <div className="bg-white">
              {allGoodToHave.map((feature, index) => renderFeatureItem(feature, 'goodToHave', index))}
            </div>
          </TabsPrimitive.Content>

          {/* Tab Content - Add Ons */}
          <TabsPrimitive.Content value="add-ons" className="flex-grow overflow-y-auto">
            <div className="bg-white">
              {allAddOns.map((feature, index) => renderFeatureItem(feature, 'addOns', index))}
            </div>
          </TabsPrimitive.Content>
        </TabsPrimitive.Root>
      </div>
    </motion.div>
  );
};

export default PolicyComparisonModern;
