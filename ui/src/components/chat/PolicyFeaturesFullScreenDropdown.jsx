import React, { useEffect, useRef, useState } from 'react';

// Full-screen Policy Features Dropdown for Desktop - Modified to keep panel open when feature is clicked
const PolicyFeaturesFullScreenDropdown = ({ 
  isOpen, 
  onClose, 
  onFeatureClick,
  policyFeatures 
}) => {
  const [selectedCategory, setSelectedCategory] = useState(null);
  const [expandedCategoryId, setExpandedCategoryId] = useState(null);
  
  if (!isOpen) return null;

  // Toggle category expansion - only one can be open at a time
  const toggleCategory = (categoryId) => {
    setExpandedCategoryId(prev => prev === categoryId ? null : categoryId);
  };

  return (
    <>
      {/* Mobile version - Full screen modal */}
      <div className="sm:hidden fixed inset-0 bg-black bg-opacity-70 z-50 flex items-center justify-center p-4">
        <div className="bg-white w-full max-w-6xl h-[90vh] rounded-2xl shadow-2xl flex flex-col overflow-hidden">
          {/* Header */}
          <div className="p-6 border-b border-gray-200 flex justify-between items-center bg-gradient-to-r from-cyan-600 to-cyan-500 text-white">
            <h3 className="text-2xl font-bold">Policy Features</h3>
            <button 
              onClick={onClose}
              className="p-2 hover:bg-cyan-700 rounded-full transition-colors duration-200"
              aria-label="Close policy features"
            >
              <svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
          
          {/* Content */}
          <div className="flex-grow overflow-y-auto p-6">
            {selectedCategory ? (
              <div>
                {/* Back button */}
                <button 
                  onClick={() => setSelectedCategory(null)}
                  className="flex items-center text-cyan-600 hover:text-cyan-800 mb-6 p-3 rounded-lg hover:bg-cyan-50 transition-colors duration-200 w-max"
                >
                  <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 19l-7 7m0 0l7-7m-7 7h18" />
                  </svg>
                  <span className="text-base font-medium">Back to Categories</span>
                </button>
                
                {/* Category title and description */}
                <div className="mb-8">
                  <h4 className="text-2xl font-bold text-cyan-700 mb-3">{selectedCategory.title}</h4>
                  <p className="text-gray-600 text-lg">{selectedCategory.description}</p>
                </div>
                
                {/* Features list - Only send to chat, don't close panel */}
                <div className="space-y-4">
                  {selectedCategory.features.map((feature, index) => (
                    <button
                      key={index}
                      onClick={() => {
                        onFeatureClick(feature);
                        // IMPORTANT: Removed onClose() call - panel stays open
                      }}
                      className="w-full text-left p-5 rounded-xl hover:bg-cyan-50 transition-colors duration-200 text-lg border border-gray-200 hover:border-cyan-300 group"
                    >
                      <div className="flex items-center justify-between">
                        <span className="text-gray-800 group-hover:text-cyan-700 font-medium">{feature}</span>
                        <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5 text-cyan-500 opacity-0 group-hover:opacity-100" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M14 5l7 7m0 0l-7-7m7 7H3" />
                        </svg>
                      </div>
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <div>
                <h3 className="text-xl font-semibold text-gray-800 mb-8 text-center">Select a feature category to explore</h3>
                
                {/* Category cards grid */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
                  {policyFeatures.map((category) => (
                    <button
                      key={category.id}
                      onClick={() => setSelectedCategory(category)}
                      className="bg-gradient-to-br from-cyan-50 to-blue-50 hover:from-cyan-100 hover:to-blue-100 rounded-2xl p-8 text-left transition-all duration-300 transform hover:-translate-y-1 hover:shadow-lg border border-cyan-100"
                    >
                      <div className="flex items-center mb-4">
                        <div className="w-12 h-12 rounded-full bg-cyan-100 flex items-center justify-center mr-4">
                          <svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6 text-cyan-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
                          </svg>
                        </div>
                        <div className="text-cyan-600 font-bold text-xl">{category.title}</div>
                      </div>
                      <div className="text-gray-600">{category.description}</div>
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
          
          {/* Footer */}
          <div className="p-6 border-t border-gray-200 bg-gray-50 text-center">
            <p className="text-gray-600 text-sm">
              Click on any feature to learn more about it in the chat. Our advisor will provide detailed information tailored to your needs.
            </p>
          </div>
        </div>
      </div>
      
      {/* Desktop version - 25% side panel with inline dropdown */}
      <div className="hidden sm:flex fixed top-0 right-0 w-1/4 h-full backdrop-blur-xl bg-gradient-to-br from-slate-900/95 to-slate-800/95 shadow-2xl z-50 flex flex-col border-l border-white/10">
        {/* Header */}
        <div className="p-5 border-b border-white/10 flex justify-between items-center">
          <div className="flex items-center gap-2">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-cyan-500 to-blue-600 flex items-center justify-center shadow-lg">
              <svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
              </svg>
            </div>
            <h3 className="text-xl font-bold text-white">Policy Features</h3>
          </div>
          <button 
            onClick={onClose}
            className="p-2 hover:bg-white/10 rounded-lg transition-all duration-200 text-white/80 hover:text-white"
            aria-label="Close policy features"
          >
            <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
        
        {/* Content */}
        <div className="flex-grow overflow-y-auto p-4 thin-scrollbar">
          <p className="text-sm text-gray-400 mb-6 text-center">Explore insurance features by category</p>
          
          {/* Inline dropdown categories */}
          <div className="space-y-3">
            {policyFeatures.map((category) => (
              <div key={category.id} className="backdrop-blur-lg bg-white/5 border border-white/10 rounded-xl overflow-hidden hover:bg-white/10 transition-all duration-200">
                {/* Category header with plus button */}
                <div 
                  className="flex items-center justify-between p-4 cursor-pointer"
                  onClick={() => toggleCategory(category.id)}
                >
                  <div className="flex items-center flex-grow min-w-0">
                    <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-cyan-500 to-blue-600 flex items-center justify-center mr-3 shadow-lg flex-shrink-0">
                      <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
                      </svg>
                    </div>
                    <div className="min-w-0">
                      <div className="text-white font-bold text-sm mb-1">{category.title}</div>
                      <div className="text-gray-400 text-xs line-clamp-2">{category.description}</div>
                    </div>
                  </div>
                  <button 
                    className="p-2 bg-white/10 hover:bg-white/20 rounded-lg shadow-sm transition-all duration-200 flex-shrink-0 ml-2"
                    aria-label={`${expandedCategoryId === category.id ? 'Collapse' : 'Expand'} ${category.title}`}
                  >
                    {expandedCategoryId === category.id ? (
                      // Chevron up when expanded
                      <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4 text-cyan-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 15l7-7 7 7" />
                      </svg>
                    ) : (
                      // Chevron down when collapsed
                      <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4 text-cyan-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                      </svg>
                    )}
                  </button>
                </div>
                
                {/* Features dropdown - shown only when this category is expanded */}
                {expandedCategoryId === category.id && (
                  <div className="bg-slate-800/50 border-t border-white/10 p-2 space-y-1">
                    {category.features.map((feature, index) => (
                      // Make the entire feature row clickable but don't close panel
                      <button
                        key={index}
                        onClick={(e) => {
                          e.stopPropagation(); // Prevent event bubbling to category
                          onFeatureClick(feature);
                          // IMPORTANT: Removed onClose() call - panel stays open
                        }}
                        className="w-full flex items-center justify-between py-2.5 px-3 hover:bg-gradient-to-r hover:from-cyan-600/20 hover:to-blue-600/20 rounded-lg transition-all duration-200 group border border-transparent hover:border-cyan-500/30"
                      >
                        <span className="text-sm text-gray-300 group-hover:text-white font-medium">{feature}</span>
                        <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4 text-cyan-400 opacity-0 group-hover:opacity-100 transition-opacity" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7l5 5m0 0l-5 5m5-5H6" />
                        </svg>
                      </button>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
        
        {/* Footer */}
        <div className="p-4 border-t border-white/10 backdrop-blur-lg bg-slate-800/50 text-center">
          <div className="flex items-center justify-center gap-2 mb-2">
            <div className="w-2 h-2 rounded-full bg-cyan-500 animate-pulse"></div>
            <p className="text-xs font-medium text-cyan-400">AI Assistant Ready</p>
          </div>
          <p className="text-gray-400 text-xs">
            Click any feature to get instant AI-powered explanations
          </p>
        </div>
      </div>
    </>
  );
};
// Chat Policy Features Dropdown Component
const ChatPolicyFeaturesDropdown = ({ 
  isOpen, 
  onClose, 
  onFeatureClick,
  policyFeatures 
}) => {
  const [selectedCategory, setSelectedCategory] = useState(null);
  const dropdownRef = useRef(null);
  
  // Close dropdown when clicking outside
  useEffect(() => {
    const handleClickOutside = (event) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        onClose();
      }
    };
    
    document.addEventListener('mousedown', handleClickOutside);
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [onClose]);
  
  if (!isOpen) return null;
  
  return (
    <div 
      ref={dropdownRef}
      className="absolute top-16 right-4 w-80 bg-white shadow-xl rounded-lg z-50 border border-gray-200"
    >
      <div className="p-4 border-b border-gray-200 flex justify-between items-center">
        <h3 className="text-lg font-semibold text-gray-800">Policy Features</h3>
        <button 
          onClick={onClose}
          className="p-1 text-gray-600 hover:bg-gray-200 rounded-full transition-colors duration-200"
          aria-label="Close policy features"
        >
          <svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>
      
      <div className="p-2">
        {selectedCategory ? (
          <div>
            <button 
              onClick={() => setSelectedCategory(null)}
              className="flex items-center text-cyan-600 hover:text-cyan-800 mb-3 p-2 rounded hover:bg-gray-100"
            >
              <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 19l-7 7m0 0l7-7m-7 7h18" />
              </svg>
              <span className="text-sm font-medium">Back to Categories</span>
            </button>
            
            <div className="mb-3">
              <h4 className="font-medium text-gray-800 mb-1">{selectedCategory.title}</h4>
              <p className="text-xs text-gray-600">{selectedCategory.description}</p>
            </div>
            
            <div className="space-y-1 max-h-60 overflow-y-auto">
              {selectedCategory.features.map((feature, index) => (
                <button
                  key={index}
                  onClick={() => {
                    onFeatureClick(feature);
                    onClose();
                  }}
                  className="w-full text-left p-2 rounded hover:bg-cyan-50 transition-colors duration-200 text-sm"
                >
                  {feature}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="space-y-1">
            {policyFeatures.map((category) => (
              <button
                key={category.id}
                onClick={() => setSelectedCategory(category)}
                className="w-full text-left p-3 rounded-lg hover:bg-gray-100 transition-colors duration-200 flex items-center justify-between group"
              >
                <div>
                  <div className="font-medium text-cyan-600">{category.title}</div>
                  <div className="text-xs text-gray-600 mt-1">{category.description}</div>
                </div>
                <svg 
                  xmlns="http://www.w3.org/2000/svg" 
                  className="h-5 w-5 text-gray-400 group-hover:text-gray-600" 
                  fill="none" 
                  viewBox="0 0 24 24" 
                  stroke="currentColor"
                >
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7m0 0l-7-7m7 7h18" />
                </svg>
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};


export default PolicyFeaturesFullScreenDropdown;
