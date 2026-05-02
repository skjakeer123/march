import React, { useState } from 'react';
import { Search, X } from 'lucide-react';
import PolicyCard from '../../policy/PolicyCard';
import { getPremiumForPolicy } from '../../../data/premiumData';

const PolicyListingScreen = React.forwardRef(({
  onGetAdvice,
  policyType,
  onCompareClick,
  comparisonFeedback,
  policiesToCompare,
  onClearComparison,
  onInitiateSelectedComparison,
  policiesData = [],
}, ref) => {
  const [sortOption, setSortOption] = useState('premium-low');
  const [searchQuery, setSearchQuery] = useState('');

  // Helper to get lowest monthly premium for a policy
  const getLowestPremium = (policy) => {
    const premiumData = getPremiumForPolicy(policy.provider || policy.company, policy.name);
    if (premiumData && premiumData.plans && premiumData.plans.length > 0) {
      return Math.min(...premiumData.plans.map(p => p.monthly));
    }
    return Infinity; // No premium data - sort to end
  };

  // Filter by policy type first
  const typeFilteredPolicies = policiesData.filter((policy) => policy.type === policyType);

  // Then filter by search query (policy name or company)
  const filteredPolicies = typeFilteredPolicies.filter((policy) => {
    if (!searchQuery.trim()) return true;
    const query = searchQuery.toLowerCase();
    return (
      policy.name?.toLowerCase().includes(query) ||
      policy.company?.toLowerCase().includes(query)
    );
  });

  const sortedPolicies = [...filteredPolicies].sort((a, b) => {
    switch (sortOption) {
      case 'premium-low': {
        const aPremium = getLowestPremium(a);
        const bPremium = getLowestPremium(b);
        // Policies without premium data go to end
        if (aPremium === Infinity && bPremium === Infinity) return 0;
        if (aPremium === Infinity) return 1;
        if (bPremium === Infinity) return -1;
        return aPremium - bPremium;
      }
      case 'premium-high': {
        const aPremium = getLowestPremium(a);
        const bPremium = getLowestPremium(b);
        // Policies without premium data go to end
        if (aPremium === Infinity && bPremium === Infinity) return 0;
        if (aPremium === Infinity) return 1;
        if (bPremium === Infinity) return -1;
        return bPremium - aPremium;
      }
      case 'rating-low':
        return a.rating - b.rating;
      case 'rating-high':
        return b.rating - a.rating;
      default:
        return 0;
    }
  });

  const screenTitle = policyType ? `${policyType} Plans` : 'All Recommended Plans';

  const disableOtherCompareButtons = policiesToCompare.length >= 5;

  return (
    <div
      ref={ref}
      id="policy-listing-section"
      className="flex flex-col h-full bg-gray-50 w-full max-w-5xl mx-auto rounded-xl shadow-lg border border-gray-200 overflow-y-auto mt-8"
    >
      <div className="flex-grow p-4 sm:p-6 md:p-8">
        <div className="flex flex-col sm:flex-row justify-between items-center mb-4 sm:mb-6">
          <h1 className="text-xl sm:text-2xl md:text-3xl lg:text-4xl font-semibold text-gray-800 mb-3 sm:mb-0">
            {screenTitle}
          </h1>

          <div className="flex items-center space-x-2 w-full sm:w-auto">
            <span className="text-gray-700 font-medium text-sm sm:text-base">Sort by:</span>
            <select
              value={sortOption}
              onChange={(event) => setSortOption(event.target.value)}
              className="px-2 sm:px-3 py-1 sm:py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-cyan-400 text-sm w-full sm:w-auto"
              aria-label="Sort policies"
            >
              <option value="premium-low">Premium (Low to High)</option>
              <option value="premium-high">Premium (High to Low)</option>
              <option value="rating-high">Rating (High to Low)</option>
              <option value="rating-low">Rating (Low to High)</option>
            </select>
          </div>
        </div>

        {/* Search Bar */}
        <div className="mb-4 sm:mb-6">
          <div className="relative">
            <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
              <Search className="h-5 w-5 text-gray-400" />
            </div>
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search by policy name or company..."
              className="w-full pl-10 pr-10 py-2 sm:py-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-cyan-400 focus:border-transparent text-sm sm:text-base"
              aria-label="Search policies"
            />
            {searchQuery && (
              <button
                onClick={() => setSearchQuery('')}
                className="absolute inset-y-0 right-0 pr-3 flex items-center text-gray-400 hover:text-gray-600"
                aria-label="Clear search"
              >
                <X className="h-5 w-5" />
              </button>
            )}
          </div>
          {searchQuery && (
            <p className="mt-2 text-sm text-gray-500">
              {filteredPolicies.length === 0
                ? `No policies found matching "${searchQuery}"`
                : `Showing ${filteredPolicies.length} ${filteredPolicies.length === 1 ? 'policy' : 'policies'} matching "${searchQuery}"`
              }
            </p>
          )}
        </div>

        {comparisonFeedback && (
          <div className="mb-4 sm:mb-6 p-2 sm:p-3 bg-cyan-100 text-cyan-800 rounded-lg text-center font-medium flex flex-col sm:flex-row justify-between items-center">
            <span className="text-sm sm:text-base">{comparisonFeedback}</span>
            {policiesToCompare.length > 0 && (
              <button
                onClick={onClearComparison}
                className="mt-2 sm:mt-0 sm:ml-4 px-3 py-1 bg-gray-200 text-gray-700 text-sm rounded-md hover:bg-gray-300 transition-colors duration-200"
                aria-label="Clear all selections"
              >
                Clear All
              </button>
            )}
          </div>
        )}

        {policyType && filteredPolicies.length > 0 && (
          <p className="text-gray-600 mb-6 sm:mb-8 text-sm sm:text-base">
            Here are some recommended {policyType.toLowerCase()} policies that might match your needs.
          </p>
        )}

        <div className="flex flex-col gap-4 sm:gap-6">
          {sortedPolicies.map((policy) => (
            <PolicyCard
              key={policy.id}
              policy={policy}
              onGetAdvice={onGetAdvice}
              onCompareClick={onCompareClick}
              isSelectedForComparison={policiesToCompare.some((item) => item.id === policy.id)}
              disableCompareButton={disableOtherCompareButtons}
              isPolicyForAdvice={false}
            />
          ))}
        </div>

        <div className="mt-6 sm:mt-10 text-center">
          {policyType ? (
            <p className="text-gray-700 text-base sm:text-lg font-semibold mb-4" />
          ) : (
            <p className="text-gray-500 text-base sm:text-lg mb-4">Please select a policy type to see plans.</p>
          )}
        </div>
      </div>

      {policiesToCompare.length > 0 && (
        <div className="fixed bottom-4 sm:bottom-6 left-1/2 transform -translate-x-1/2 bg-white p-2 sm:p-4 shadow-lg border border-gray-200 rounded-xl flex justify-center items-center space-x-2 sm:space-x-4 z-30 w-11/12 sm:w-auto">
          <button
            onClick={onInitiateSelectedComparison}
            disabled={policiesToCompare.length < 1}
            className={`font-bold py-2 sm:py-3 px-4 sm:px-8 rounded-xl shadow-lg transition duration-300 ease-in-out transform hover:scale-105 focus:outline-none focus:ring-4 text-sm sm:text-base ${
              policiesToCompare.length >= 1
                ? 'bg-purple-500 hover:bg-purple-600 text-white focus:ring-purple-300 shadow-xl'
                : 'bg-gray-300 text-gray-500 cursor-not-allowed'
            }`}
            aria-label={`Compare ${policiesToCompare.length} policies`}
          >
            Compare ({policiesToCompare.length})
          </button>
          <button
            onClick={onClearComparison}
            className="font-bold py-1 sm:py-2 px-3 sm:px-6 rounded-xl shadow-md transition duration-300 ease-in-out transform hover:scale-105 focus:outline-none focus:ring-4 bg-gray-200 text-gray-700 hover:bg-gray-300 focus:ring-gray-300 text-sm sm:text-base"
            aria-label="Clear all selections"
          >
            Clear All
          </button>
        </div>
      )}
    </div>
  );
});

export default PolicyListingScreen;

