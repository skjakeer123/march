import React, { useState, useMemo } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { X, ChevronDown, ChevronRight, Check, XIcon, Minus, IndianRupee } from 'lucide-react';
import { getPremiumForPolicy, formatIndianCurrency } from '../../data/premiumData';

const PolicyComparisonHorizontal = ({
  policies,
  onClose,
  onSendMessage,
  isSplitView = false,
  onFeatureClick
}) => {
  const [expandedRows, setExpandedRows] = useState(new Set());

  // Helper to get lowest premium for a policy
  const getLowestPremium = (policy) => {
    const premiumData = getPremiumForPolicy(policy.provider || policy.company, policy.name);
    if (premiumData && premiumData.plans && premiumData.plans.length > 0) {
      return Math.min(...premiumData.plans.map(p => p.monthly));
    }
    return Infinity;
  };

  // Sort policies by lowest premium (ascending) - must be called before early return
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

  const policiesToDisplay = sortedPolicies;
  
  // Extract unique features per category
  const extractFeatureName = (featureString) => {
    if (!featureString) return '';
    const colonIndex = featureString.indexOf(':');
    return colonIndex !== -1 ? featureString.substring(0, colonIndex).trim() : featureString.trim();
  };
  
  const extractFeatureValue = (featureString) => {
    if (!featureString) return '';
    const colonIndex = featureString.indexOf(':');
    return colonIndex !== -1 ? featureString.substring(colonIndex + 1).trim() : '';
  };
  
  // Get all unique features
  const allMustHave = [...new Set(
    policiesToDisplay.flatMap(p => (p.mustHave || p.benefits || []).map(extractFeatureName))
  )].filter(f => f).sort();
  
  const allGoodToHave = [...new Set(
    policiesToDisplay.flatMap(p => (p.goodToHave || p.exclusions || []).map(extractFeatureName))
  )].filter(f => f).sort();
  
  const allAddOns = [...new Set(
    policiesToDisplay.flatMap(p => (p.addOns || p.eligibility || []).map(extractFeatureName))
  )].filter(f => f).sort();
  
  // Get feature value for a specific policy
  const getFeatureForPolicy = (policy, featureName, propertyName) => {
    const propertyMap = {
      'mustHave': 'benefits',
      'goodToHave': 'exclusions',
      'addOns': 'eligibility'
    };
    const items = policy[propertyName] || policy[propertyMap[propertyName]] || [];
    const matchingItem = items.find(i => i.startsWith(featureName + ':') || i === featureName);
    
    if (!matchingItem) return { hasValue: false, value: '', displayValue: '-' };
    
    const value = extractFeatureValue(matchingItem);
    const displayValue = value || '✓';
    
    return { hasValue: true, value, displayValue };
  };
  
  const toggleRow = (featureName) => {
    setExpandedRows(prev => {
      const newSet = new Set(prev);
      if (newSet.has(featureName)) {
        newSet.delete(featureName);
      } else {
        newSet.add(featureName);
      }
      return newSet;
    });
  };
  
  const renderFeatureRow = (featureName, propertyName, categoryColor) => {
    const isExpanded = expandedRows.has(featureName);
    const policyValues = policiesToDisplay.map(policy => 
      getFeatureForPolicy(policy, featureName, propertyName)
    );
    
    // Check if this feature has any detailed values (not just checkmarks)
    const hasDetails = policyValues.some(pv => pv.hasValue && pv.value);
    
    return (
      <React.Fragment key={featureName}>
        {/* Main Row */}
        <tr className="border-b border-gray-200 hover:bg-gray-50 transition-colors">
          <td className="py-4 px-4 sticky left-0 bg-white z-10">
            <button
              onClick={() => hasDetails && toggleRow(featureName)}
              className={`flex items-center gap-2 text-left group ${hasDetails ? 'cursor-pointer' : 'cursor-default'}`}
            >
              {hasDetails && (
                <motion.div
                  animate={{ rotate: isExpanded ? 90 : 0 }}
                  transition={{ duration: 0.2 }}
                >
                  <ChevronRight className="w-4 h-4 text-gray-500" />
                </motion.div>
              )}
              {!hasDetails && <div className="w-4" />}
              <span className={`font-medium text-gray-800 ${hasDetails ? 'group-hover:text-cyan-700' : ''} transition-colors`}>
                {featureName}
              </span>
            </button>
          </td>
          
          {/* Policy Columns */}
          {policyValues.map((pv, idx) => (
            <td key={idx} className="py-4 px-4 text-center">
              {pv.hasValue ? (
                !pv.value ? (
                  <div className="inline-flex items-center justify-center w-8 h-8 rounded-full bg-green-100">
                    <Check className="w-5 h-5 text-green-600" />
                  </div>
                ) : (
                  <span className="text-sm text-gray-700 font-medium">{pv.displayValue}</span>
                )
              ) : (
                <div className="inline-flex items-center justify-center w-8 h-8 rounded-full bg-gray-100">
                  <Minus className="w-4 h-4 text-gray-400" />
                </div>
              )}
            </td>
          ))}
        </tr>
        
        {/* Expanded Detail Row */}
        <AnimatePresence>
          {isExpanded && hasDetails && (
            <motion.tr
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              transition={{ duration: 0.2 }}
              className="bg-gray-50"
            >
              <td colSpan={policiesToDisplay.length + 1} className="py-3 px-4">
                <div className="ml-6 space-y-2">
                  {policyValues.map((pv, idx) => (
                    pv.value && (
                      <div key={idx} className="flex items-start gap-3 p-3 bg-white rounded-lg border border-gray-200">
                        <div className="w-6 h-6 rounded-full bg-cyan-100 text-cyan-700 flex items-center justify-center text-sm font-bold flex-shrink-0">
                          {idx + 1}
                        </div>
                        <div>
                          <div className="font-semibold text-gray-700 text-sm mb-1">
                            {policiesToDisplay[idx].name}
                          </div>
                          <div className="text-sm text-gray-600">
                            {pv.value}
                          </div>
                        </div>
                      </div>
                    )
                  ))}
                </div>
              </td>
            </motion.tr>
          )}
        </AnimatePresence>
      </React.Fragment>
    );
  };
  
  const renderCategorySection = (title, features, propertyName, bgColor, textColor) => {
    if (features.length === 0) return null;
    
    return (
      <>
        {/* Category Header */}
        <tr className={`${bgColor} sticky top-14 z-20`}>
          <th colSpan={policiesToDisplay.length + 1} className="py-3 px-4 text-left">
            <span className={`text-sm font-bold ${textColor} uppercase tracking-wide`}>
              {title}
            </span>
          </th>
        </tr>
        
        {/* Feature Rows */}
        {features.map(feature => renderFeatureRow(feature, propertyName, textColor))}
      </>
    );
  };
  
  return (
    <div className={`fixed inset-y-0 right-0 bg-white shadow-2xl z-50 flex flex-col border-l border-gray-200 transition-all duration-300 ${isSplitView ? 'w-full lg:w-2/3' : 'w-full'}`}>
      {/* Header */}
      <div className="flex items-center justify-between p-4 border-b border-gray-200 bg-gradient-to-r from-cyan-600 to-blue-600 sticky top-0 z-30">
        <h2 className="text-xl font-bold text-white">Policy Comparison</h2>
        <button
          onClick={onClose}
          className="p-2 hover:bg-white/20 rounded-lg transition-colors"
          aria-label="Close comparison"
        >
          <X className="w-6 h-6 text-white" />
        </button>
      </div>
      
      {/* Table Container */}
      <div className="flex-grow overflow-auto">
        <table className="w-full border-collapse">
          <thead className="bg-gray-100 sticky top-0 z-20">
            <tr>
              {/* Feature Column Header */}
              <th className="py-4 px-4 text-left font-semibold text-gray-700 border-b border-gray-300 sticky left-0 bg-gray-100 z-10 min-w-[250px]">
                Feature
              </th>
              
              {/* Policy Headers */}
              {policiesToDisplay.map((policy, idx) => {
                const premiumData = getPremiumForPolicy(policy.provider || policy.company, policy.name);
                const lowestPlan = premiumData?.plans?.[0];

                return (
                  <th key={idx} className="py-4 px-4 text-center font-semibold text-gray-700 border-b border-gray-300 min-w-[150px]">
                    <div className="flex flex-col items-center gap-2">
                      <div className="w-10 h-10 rounded-full bg-gradient-to-br from-cyan-500 to-blue-600 text-white flex items-center justify-center text-lg font-bold">
                        {idx + 1}
                      </div>
                      <div className="text-sm font-bold text-gray-900">{policy.name}</div>
                      <div className="text-xs text-gray-600">{policy.provider || policy.type}</div>
                      {/* Premium Display */}
                      {lowestPlan && (
                        <div className="flex items-center gap-0.5 mt-1 bg-green-50 px-2 py-1 rounded-full">
                          <IndianRupee className="w-3 h-3 text-green-600" />
                          <span className="text-xs font-semibold text-green-700">{lowestPlan.monthly}/mo</span>
                        </div>
                      )}
                    </div>
                  </th>
                );
              })}
            </tr>
          </thead>
          
          <tbody>
            {/* Must Have Features */}
            {renderCategorySection('Must Have Features', allMustHave, 'mustHave', 'bg-green-50', 'text-green-700')}
            
            {/* Good to Have Features */}
            {renderCategorySection('Good to Have Features', allGoodToHave, 'goodToHave', 'bg-blue-50', 'text-blue-700')}
            
            {/* Add-ons */}
            {renderCategorySection('Add-ons & Eligibility', allAddOns, 'addOns', 'bg-purple-50', 'text-purple-700')}
          </tbody>
        </table>
      </div>
      
      {/* Footer */}
      <div className="p-4 border-t border-gray-200 bg-gray-50">
        <div className="flex items-center justify-between">
          <div className="text-sm text-gray-600">
            Comparing <span className="font-semibold text-gray-900">{policiesToDisplay.length}</span> policies
          </div>
          {onSendMessage && (
            <button
              onClick={() => onSendMessage('I need more details about these policies')}
              className="px-4 py-2 bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-700 hover:to-blue-700 text-white text-sm font-semibold rounded-lg shadow-md hover:shadow-lg transition-all"
            >
              Ask AI for Help
            </button>
          )}
        </div>
      </div>
    </div>
  );
};

export default PolicyComparisonHorizontal;
