import React, { useEffect, useRef, useState, useMemo } from 'react';
import { Sun, Moon, X, Filter, ChevronLeft, ArrowUpDown, Search, IndianRupee } from 'lucide-react';
import PolicyCard from "../policy/PolicyCard";
import { getPremiumForPolicy } from '../../data/premiumData';
import useSwipeGesture from '../../hooks/useSwipeGesture';
import useResponsive from '../../hooks/useResponsive';

// MenuSidePanel Component - Mobile responsive adjustments
const MenuSidePanel = ({ 
  isOpen, 
  onClose,
  selectedPolicyType,
  setSelectedPolicyType,
  policiesToCompare,
  onCompareClick,
  onClearComparison,
  onGetAdvice,
  onUploadDocument,
  comparisonFeedback,
  onChatWithPolicies,
  policyForAdvice,
  setShowMenuSidePanel,
  policiesData = [],  // Default to empty array
  onShowComparePaymentModal // New prop for showing compare payment modal
}) => {
  const [showPlans, setShowPlans] = useState(false);
  const [isScrolled, setIsScrolled] = useState(false);
  const [isDark, setIsDark] = useState(false);
  const [selectedProvider, setSelectedProvider] = useState('All');
  const [showFilters, setShowFilters] = useState(false);
  const [sortOrder, setSortOrder] = useState('premium-asc'); // 'premium-asc', 'premium-desc', 'name-asc', 'name-desc'
  const [searchQuery, setSearchQuery] = useState('');

  // Auto-show plans when panel opens with pre-selected policies
  useEffect(() => {
    if (isOpen && !showPlans) {
      const hasSelectedPolicies = (policiesToCompare && policiesToCompare.length > 0) || policyForAdvice;
      if (hasSelectedPolicies) {
        // Determine the policy type from selected policies
        const referencePolicy = policyForAdvice || (policiesToCompare && policiesToCompare[0]);
        if (referencePolicy && referencePolicy.type) {
          // Set the policy type if not already set or if it differs
          if (!selectedPolicyType || selectedPolicyType !== referencePolicy.type) {
            setSelectedPolicyType(referencePolicy.type);
          }
        }
        // Show the plans list so selected policies are visible and highlighted
        setShowPlans(true);
      }
    }
  }, [isOpen]);

  // Mobile responsiveness hooks
  const { isMobile, isSmallPhone } = useResponsive();

  // Swipe to close gesture for mobile
  const { handlers: swipeHandlers } = useSwipeGesture({
    onSwipeRight: () => {
      if (isOpen && isMobile) {
        onClose();
      }
    },
    threshold: 80,
    velocityThreshold: 0.4,
  });

  // Helper to get lowest monthly premium for a policy
  const getLowestPremium = (policy) => {
    const premiumData = getPremiumForPolicy(policy.provider || policy.company, policy.name);
    if (premiumData && premiumData.plans && premiumData.plans.length > 0) {
      return Math.min(...premiumData.plans.map(p => p.monthly));
    }
    return Infinity; // No premium data - sort to end
  };
  
  const policyListingRef = useRef(null);
  const panelContentRef = useRef(null);
  const originalSectionRef = useRef(null);
  
  // Get unique providers for the selected policy type
  const providers = useMemo(() => {
    const relevantPolicies = selectedPolicyType
      ? policiesData.filter(p => p.type === selectedPolicyType)
      : policiesData;
    return ['All', ...new Set(relevantPolicies.map(p => p.company))].sort();
  }, [policiesData, selectedPolicyType]);

  // Filter policies based on type, provider, and search query
  const filteredPolicies = useMemo(() => {
    return policiesData.filter(policy => {
      const typeMatch = selectedPolicyType ? policy.type === selectedPolicyType : true;
      const providerMatch = selectedProvider === 'All' || policy.company === selectedProvider;

      // Search filter - match policy name or company
      const searchMatch = !searchQuery.trim() ||
        policy.name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
        policy.company?.toLowerCase().includes(searchQuery.toLowerCase());

      return typeMatch && providerMatch && searchMatch;
    });
  }, [policiesData, selectedPolicyType, selectedProvider, searchQuery]);
  
  // Sort policies based on sortOrder
  const sortedPolicies = useMemo(() => {
    return [...filteredPolicies].sort((a, b) => {
      switch (sortOrder) {
        case 'premium-asc': {
          const aPremium = getLowestPremium(a);
          const bPremium = getLowestPremium(b);
          if (aPremium === Infinity && bPremium === Infinity) return 0;
          if (aPremium === Infinity) return 1;
          if (bPremium === Infinity) return -1;
          return aPremium - bPremium;
        }
        case 'premium-desc': {
          const aPremium = getLowestPremium(a);
          const bPremium = getLowestPremium(b);
          if (aPremium === Infinity && bPremium === Infinity) return 0;
          if (aPremium === Infinity) return 1;
          if (bPremium === Infinity) return -1;
          return bPremium - aPremium;
        }
        case 'name-asc':
          return a.name.localeCompare(b.name);
        case 'name-desc':
          return b.name.localeCompare(a.name);
        default:
          return 0;
      }
    });
  }, [filteredPolicies, sortOrder]);

  // Cycle through sort options
  const toggleSortOrder = () => {
    setSortOrder(prev => {
      switch (prev) {
        case 'premium-asc': return 'premium-desc';
        case 'premium-desc': return 'name-asc';
        case 'name-asc': return 'name-desc';
        case 'name-desc': return 'premium-asc';
        default: return 'premium-asc';
      }
    });
  };

  // Get sort label for display
  const getSortLabel = () => {
    switch (sortOrder) {
      case 'premium-asc': return '₹↑';
      case 'premium-desc': return '₹↓';
      case 'name-asc': return 'A-Z';
      case 'name-desc': return 'Z-A';
      default: return '₹↑';
    }
  };

  // Get sort description for tooltip
  const getSortDescription = () => {
    switch (sortOrder) {
      case 'premium-asc': return 'Premium: Low to High';
      case 'premium-desc': return 'Premium: High to Low';
      case 'name-asc': return 'Name: A to Z';
      case 'name-desc': return 'Name: Z to A';
      default: return 'Premium: Low to High';
    }
  };
  
  // Handle Get Plans click
  const handleGetPlansClick = () => {
    if (selectedPolicyType) {
      setShowPlans(true);
      // Scroll to policy listing after it renders
      setTimeout(() => {
        if (policyListingRef.current) {
          policyListingRef.current.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
      }, 100);
    }
  };
  
  // MODIFIED: Handle policy type change from floating buttons
  const handlePolicyTypeChange = (type) => {
    setSelectedPolicyType(type);
    // Reset filters
    setSelectedProvider('All');
    setShowFilters(false);
    // Hide the plans view and scroll back to the top to show the policy selection section
    setShowPlans(false);
    // Scroll to top of panel
    if (panelContentRef.current) {
      panelContentRef.current.scrollTo({ top: 0, behavior: 'smooth' });
    }
  };
  
  // Handle scroll to detect if user has scrolled past the original section
  useEffect(() => {
    const handleScroll = () => {
      if (panelContentRef.current && originalSectionRef.current && showPlans) {
        const panelRect = panelContentRef.current.getBoundingClientRect();
        const sectionRect = originalSectionRef.current.getBoundingClientRect();
        
        // Check if the original section is out of view (scrolled up)
        setIsScrolled(sectionRect.bottom < panelRect.top);
      }
    };
    
    const panelContent = panelContentRef.current;
    if (panelContent) {
      panelContent.addEventListener('scroll', handleScroll);
      // Initial check
      handleScroll();
    }
    
    return () => {
      if (panelContent) {
        panelContent.removeEventListener('scroll', handleScroll);
      }
    };
  }, [showPlans]);
  
  // Close on back button for mobile
  useEffect(() => {
    if (!isOpen) return;

    const handlePopState = () => {
      onClose();
    };

    window.history.pushState({ policySidePanelOpen: true }, '');
    window.addEventListener('popstate', handlePopState);

    return () => {
      window.removeEventListener('popstate', handlePopState);
    };
  }, [isOpen, onClose]);

  return (
    <>
    {/* Backdrop for mobile */}
    {isOpen && (
      <div 
        className="fixed inset-0 bg-black/40 z-30 sm:hidden"
        onClick={onClose}
      />
    )}
    
    <div
      {...swipeHandlers}
      className={`
      ${isDark
        ? 'bg-slate-900/95 backdrop-blur-xl border-slate-700'
        : 'bg-white backdrop-blur-xl border-white/20'}
      fixed inset-y-0 right-0 w-full sm:w-1/2 shadow-2xl z-40
      flex flex-col sm:rounded-l-xl border-l transition-all duration-300 ease-in-out
      ${isOpen ? 'translate-x-0' : 'translate-x-full'}
      pt-12 sm:pt-16
      touch-pan-y
    `}>
      {/* Panel Header - Mobile optimized */}
      <div className={`
        p-3 sm:p-4 border-b flex justify-between items-center
        ${isDark ? 'border-slate-700/50' : 'border-gray-200/50'}
      `}>
        {/* Mobile back button */}
        <button
          onClick={onClose}
          className="sm:hidden p-2 -ml-1 mr-2 rounded-full hover:bg-gray-100 active:bg-gray-200 transition-colors min-w-[44px] min-h-[44px] flex items-center justify-center"
          aria-label="Close panel"
        >
          <ChevronLeft className="w-6 h-6 text-gray-600" />
        </button>
        
        <h2 className={`text-lg sm:text-xl font-semibold flex-1 ${isDark ? 'text-white' : 'text-gray-800'}`}>
          Policy Selection
        </h2>
        
        {/* Desktop close button */}
        <button
          onClick={onClose}
          className="hidden sm:flex p-2 rounded-full hover:bg-gray-100 active:bg-gray-200 transition-colors min-w-[44px] min-h-[44px] items-center justify-center"
          aria-label="Close panel"
        >
          <X className="w-5 h-5 text-gray-500" />
        </button>
      </div>
      
      {/* Panel Content - Scrollable */}
      <div ref={panelContentRef} className="flex-grow overflow-y-auto">
        {/* Floating Policy Type Buttons - Only show when plans are displayed AND scrolled down */}
        {showPlans && isScrolled && (
          <div className={`
            sticky top-0 z-10 p-2 sm:p-3 border-b shadow-sm transition-all duration-300
            ${isDark 
              ? 'bg-slate-900/95 backdrop-blur-lg border-slate-700/50' 
              : 'bg-white/95 backdrop-blur-lg border-gray-200/50'}
            ${isScrolled ? 'py-1' : 'py-2 sm:py-3'}
          `}>
            <div className="flex justify-center space-x-1 sm:space-x-2">
              {['Health', 'Term', 'Life'].map((type) => {
                const isComingSoon = type === 'Term' || type === 'Life';
                return (
                  <button
                    key={type}
                    onClick={() => !isComingSoon && handlePolicyTypeChange(type)}
                    disabled={isComingSoon}
                    className={`relative px-2 sm:px-3 py-1 rounded-full text-xs font-medium transition-all duration-300
                      ${isComingSoon ? 'opacity-60 cursor-not-allowed' : ''}
                      ${selectedPolicyType === type
                        ? 'bg-gradient-to-r from-cyan-600 to-blue-600 text-white shadow-lg'
                        : isDark
                          ? 'bg-slate-800/50 backdrop-blur-lg text-gray-300 hover:bg-slate-700/50'
                          : 'bg-white/60 backdrop-blur-lg text-gray-700 hover:bg-white/80 border border-gray-200/50'
                      } ${isScrolled ? 'text-[10px] px-1 sm:px-2 py-0.5' : ''}`}
                    aria-label={`${isComingSoon ? 'Coming soon - ' : 'Select '}${type} insurance`}
                    aria-pressed={selectedPolicyType === type}
                    aria-disabled={isComingSoon}
                  >
                    {isComingSoon && !isScrolled && (
                      <span className="absolute -top-1 -right-1 bg-amber-500 text-white text-[6px] font-bold px-1 py-0.5 rounded-full">
                        Soon
                      </span>
                    )}
                    {type}
                  </button>
                );
              })}
            </div>
          </div>
        )}
        
        {/* Policy Type Selection - Original section */}
        <div ref={originalSectionRef} className={`
          p-3 sm:p-4 border-b
          ${isDark ? 'border-slate-700/50' : 'border-gray-200/50'}
        `}>
          <h3 className={`text-base sm:text-lg font-semibold mb-2 sm:mb-3 ${isDark ? 'text-white' : 'text-gray-800'}`}>
            Select Policy Type
          </h3>
          <div className="grid grid-cols-3 gap-2 sm:gap-3">
            {['Health', 'Term', 'Life'].map((type) => {
              const isComingSoon = type === 'Term' || type === 'Life';
              return (
                <button
                  key={type}
                  onClick={() => {
                    if (!isComingSoon) {
                      setSelectedPolicyType(type);
                      setShowPlans(false); // Reset plans view when type changes
                    }
                  }}
                  disabled={isComingSoon}
                  className={`
                    relative flex flex-col items-center p-2 sm:p-3 rounded-xl transition duration-300 ease-in-out transform focus:outline-none focus:ring-2
                    backdrop-blur-lg border
                    ${isComingSoon 
                      ? 'opacity-60 cursor-not-allowed'
                      : 'hover:-translate-y-1'
                    }
                    ${selectedPolicyType === type
                      ? isDark
                        ? 'bg-gradient-to-br from-cyan-500/20 to-blue-500/20 border-2 border-cyan-500 shadow-[0_0_30px_rgba(6,182,212,0.3)] text-white ring-cyan-500'
                        : 'bg-gradient-to-br from-cyan-50 to-blue-50 border-2 border-cyan-500 shadow-lg text-cyan-900 ring-cyan-300'
                      : isDark
                        ? 'bg-slate-800/50 border-slate-600 hover:bg-slate-700/50 text-gray-300 focus:ring-cyan-400'
                        : 'bg-white/60 border-white/40 hover:bg-white/80 text-gray-800 focus:ring-cyan-400'
                    }
                  `}
                  aria-label={`${isComingSoon ? 'Coming soon - ' : 'Select '}${type} insurance`}
                  aria-pressed={selectedPolicyType === type}
                  aria-disabled={isComingSoon}
                >
                  {isComingSoon && (
                    <span className="absolute -top-1 -right-1 bg-gradient-to-r from-amber-500 to-orange-500 text-white text-[8px] sm:text-[10px] font-bold px-1.5 py-0.5 rounded-full shadow-lg">
                      Soon
                    </span>
                  )}
                  {type === 'Health' && (
                    <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5 sm:h-6 sm:w-6 text-cyan-600 mb-1" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4.318 6.318a4.5 4.5 0 000 6.364L12 20.364l7.682-7.682a4.5 4.5 0 00-6.364-6.364L12 7.636l-1.318-1.318a4.5 4.5 0 00-6.364 0z" />
                    </svg>
                  )}
                  {type === 'Term' && (
                    <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5 sm:h-6 sm:w-6 text-green-600 mb-1" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
                    </svg>
                  )}
                  {type === 'Life' && (
                    <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5 sm:h-6 sm:w-6 text-purple-600 mb-1" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
                    </svg>
                  )}
                  <span className={`text-xs sm:text-sm font-semibold ${isDark ? 'text-gray-200' : 'text-gray-800'}`}>{type}</span>
                </button>
              );
            })}
          </div>
        </div>
        
        {/* Get Plans Button */}
        <div className={`p-3 sm:p-4 border-b flex justify-center ${isDark ? 'border-slate-700/50' : 'border-gray-200/50'}`}>
          <button
            onClick={handleGetPlansClick}
            disabled={!selectedPolicyType}
            className={`font-medium py-2 px-4 sm:px-6 rounded-lg transition duration-300 ease-in-out transform hover:scale-105 focus:outline-none focus:ring-2 text-sm sm:text-base
              ${selectedPolicyType 
                ? 'bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-500 hover:to-blue-500 text-white focus:ring-cyan-300 shadow-lg hover:shadow-xl' 
                : isDark
                  ? 'bg-slate-700 text-gray-500 cursor-not-allowed'
                  : 'bg-gray-300 text-gray-500 cursor-not-allowed'}`}
            aria-label="Get insurance plans"
          >
            Get Plans
          </button>
        </div>
        
        {/* Policy Listing - Conditionally shown */}
        {showPlans && selectedPolicyType && (
          <div ref={policyListingRef} className="p-3 sm:p-4">
            <div className="flex justify-between items-center mb-3 sm:mb-4">
              <h3 className={`text-base sm:text-lg font-semibold ${isDark ? 'text-white' : 'text-gray-800'}`}>
                {selectedPolicyType} Plans
              </h3>
              <div className="flex items-center gap-2">
                {/* Sort Button */}
                <button
    onClick={() =>
      setSortOrder(prev =>
        prev === 'premium-asc' ? 'premium-desc' : 'premium-asc'
      )
    }
    className={`p-2 rounded-lg transition-colors flex items-center gap-1 ${
      sortOrder.includes('premium')
        ? 'bg-green-100 text-green-700 hover:bg-green-200'
        : isDark
        ? 'hover:bg-slate-800 text-gray-300'
        : 'hover:bg-gray-100 text-gray-600'
    }`}
    title="Sort by Premium"
  >
    <IndianRupee className="w-4 h-4" />
    <span className="text-xs font-medium">
      {sortOrder === 'premium-desc' ? '↓' : '↑'}
    </span>
  </button>

  {/* 🔤 NAME SORT */}
  <button
    onClick={() =>
      setSortOrder(prev =>
        prev === 'name-asc' ? 'name-desc' : 'name-asc'
      )
    }
    className={`p-2 rounded-lg transition-colors flex items-center gap-1 ${
      sortOrder.includes('name')
        ? 'bg-blue-100 text-blue-700 hover:bg-blue-200'
        : isDark
        ? 'hover:bg-slate-800 text-gray-300'
        : 'hover:bg-gray-100 text-gray-600'
    }`}
    title="Sort by Name"
  >
    <ArrowUpDown className="w-4 h-4" />
    <span className="text-xs font-medium">
      {sortOrder === 'name-desc' ? 'Z-A' : 'A-Z'}
    </span>
  </button>

  {/* 🔍 FILTER BUTTON (UNCHANGED) */}
  <button
    onClick={() => setShowFilters(!showFilters)}
    className={`p-2 rounded-lg transition-colors ${
      showFilters 
        ? 'bg-cyan-100 text-cyan-700' 
        : isDark 
        ? 'hover:bg-slate-800 text-gray-300' 
        : 'hover:bg-gray-100 text-gray-600'
    }`}
    aria-label="Toggle filters"
  >
    <Filter className="w-5 h-5" />
  </button>

              </div>
            </div>

            {/* Search Bar */}
            <div className="mb-3 sm:mb-4">
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                  <Search className={`h-4 w-4 ${isDark ? 'text-gray-500' : 'text-gray-400'}`} />
                </div>
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Search by policy name or company..."
                  className={`w-full pl-9 pr-9 py-2 rounded-lg border focus:outline-none focus:ring-2 focus:ring-cyan-400 focus:border-transparent text-sm ${
                    isDark
                      ? 'bg-slate-800/70 border-slate-600 text-white placeholder-gray-500'
                      : 'bg-white border-gray-300 text-gray-900 placeholder-gray-400'
                  }`}
                  aria-label="Search policies"
                />
                {searchQuery && (
                  <button
                    onClick={() => setSearchQuery('')}
                    className={`absolute inset-y-0 right-0 pr-3 flex items-center ${
                      isDark ? 'text-gray-500 hover:text-gray-300' : 'text-gray-400 hover:text-gray-600'
                    }`}
                    aria-label="Clear search"
                  >
                    <X className="h-4 w-4" />
                  </button>
                )}
              </div>
              {searchQuery && (
                <p className={`mt-1.5 text-xs ${isDark ? 'text-gray-400' : 'text-gray-500'}`}>
                  {filteredPolicies.length === 0
                    ? `No policies found matching "${searchQuery}"`
                    : `Showing ${filteredPolicies.length} ${filteredPolicies.length === 1 ? 'policy' : 'policies'} matching "${searchQuery}"`
                  }
                </p>
              )}
            </div>

            {/* Filter Controls - Modern Design */}
            {showFilters && (
              <div className={`mb-4 p-4 rounded-2xl backdrop-blur-lg ${
                isDark 
                  ? 'bg-gradient-to-br from-slate-800/60 to-slate-900/60 border border-slate-700/50' 
                  : 'bg-gradient-to-br from-white/80 to-gray-50/80 border border-gray-200/50'
              }`}>
                {/* Provider Filter - 30% width, left aligned */}
                <div className="mb-4">
                  <label className={`block text-xs font-semibold uppercase tracking-wider mb-2 ${
                    isDark ? 'text-cyan-400' : 'text-cyan-700'
                  }`}>
                    Insurance Provider
                  </label>
                  <div className="relative w-[30%] min-w-[120px]">
                    <select
                      value={selectedProvider}
                      onChange={(e) => setSelectedProvider(e.target.value)}
                      className={`w-full px-3 py-2 rounded-lg border-2 appearance-none pr-8 transition-all text-sm ${
                        isDark 
                          ? 'bg-slate-800/70 border-slate-600 text-white hover:border-cyan-500 focus:border-cyan-400' 
                          : 'bg-white/90 border-gray-200 text-gray-900 hover:border-cyan-400 focus:border-cyan-500'
                      } focus:outline-none focus:ring-4 focus:ring-cyan-500/20`}
                    >
                      {providers.map(provider => (
                        <option key={provider} value={provider}>{provider}</option>
                      ))}
                    </select>
                    <div className="absolute right-2 top-1/2 -translate-y-1/2 pointer-events-none">
                      <svg className="w-4 h-4 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                      </svg>
                    </div>
                  </div>
                </div>

                {/* Results Count */}
                <div className={`mt-3 pt-3 border-t text-center text-xs ${
                  isDark ? 'border-slate-700 text-gray-400' : 'border-gray-200 text-gray-500'
                }`}>
                  Showing {filteredPolicies.length} {filteredPolicies.length === 1 ? 'policy' : 'policies'}
                </div>
              </div>
            )}
            
            {comparisonFeedback && (
              <div className={`
                mb-3 sm:mb-4 p-2 sm:p-3 rounded-lg text-center font-medium flex flex-col sm:flex-row justify-between items-center
                backdrop-blur-lg
                ${isDark 
                  ? 'bg-cyan-500/20 text-cyan-400 border border-cyan-500/30' 
                  : 'bg-cyan-100 text-cyan-800'}
              `}>
                <span className="text-sm sm:text-base">{comparisonFeedback}</span>
                {policiesToCompare.length > 0 && (
                  <button
                    onClick={onClearComparison}
                    className={`
                      mt-2 sm:mt-0 sm:ml-4 px-3 py-1 text-sm rounded-md transition-colors duration-200
                      ${isDark 
                        ? 'bg-slate-700 text-gray-300 hover:bg-slate-600' 
                        : 'bg-gray-200 text-gray-700 hover:bg-gray-300'}
                    `}
                    aria-label="Clear all selections"
                  >
                    Clear All
                  </button>
                )}
              </div>
            )}
            
            <div className="space-y-3 sm:space-y-4">
              {sortedPolicies.map((policy) => (
                <PolicyCard
                  key={policy.id}
                  policy={policy}
                  onGetAdvice={(policy) => {
                    // Call onGetAdvice which handles subscription check
                    // Don't close panel here - let the parent handle it based on subscription status
                    onGetAdvice(policy);
                  }}
                  onCompareClick={onCompareClick}
                  isSelectedForComparison={policiesToCompare.some(p => p.id === policy.id)}
                  disableCompareButton={policiesToCompare.length >= 2 && !policiesToCompare.some(p => p.id === policy.id)} // Updated to 5
                  isPolicyForAdvice={policyForAdvice && policy.id === policyForAdvice.id}
                />
              ))}
            </div>
            
            {/* Upload Document Button */}
            <div className="mt-4 sm:mt-6 text-center">
              
            </div>
          </div>
        )}
      </div>
      
      {/* Floating comparison bar */}
{policiesToCompare.length > 0 && (
  <div
    className="
      fixed bottom-4 left-1/2 transform -translate-x-1/2 
      px-3 py-2 rounded-2xl shadow-lg 
      flex items-center justify-center gap-2
      z-30 bg-white border border-gray-200
    "
  >

    {/* 🔹 CHIPS */}
    {policiesToCompare.map((policy) => {
      const firstWord = policy.name.split(" ")[0];

      return (
        <div
          key={policy.id}
          className="relative group bg-cyan-100 text-cyan-800 px-3 py-1.5 rounded-lg text-sm font-medium"
        >
          {/* ❌ REMOVE ICON */}
          <button
            onClick={() => onCompareClick(policy)}
            className="absolute -top-1 -right-1 bg-red-500 text-white rounded-full w-4 h-4 flex items-center justify-center text-[10px]"
          >
            ×
          </button>

          {/* SHORT NAME */}
          {firstWord}

          {/* ✅ WHITE TOOLTIP */}
          <div className="absolute -top-8 left-1/2 -translate-x-1/2 hidden group-hover:block bg-white text-black px-3 py-1 rounded text-xs whitespace-nowrap z-50 shadow-md border border-gray-200">
            {policy.name}
          </div>
        </div>
      );
    })}

    {/* 🔹 COMPARE BUTTON */}
    {policiesToCompare.length > 1 && (
      <button
        onClick={() => onChatWithPolicies(policiesToCompare)}
        className="bg-gradient-to-r from-purple-500 to-pink-500 text-white px-4 py-1.5 rounded-lg text-sm font-medium whitespace-nowrap"
      >
        Compare ({policiesToCompare.length})
      </button>
    )}

    {/* 🔹 CLEAR ALL */}
    <button
      onClick={onClearComparison}
      className="bg-gray-200 text-gray-700 px-4 py-1.5 rounded-lg text-sm font-medium whitespace-nowrap"
    >
      Clear All
    </button>

  </div>
)}    </div>
    </>
  );
};

export default MenuSidePanel;
