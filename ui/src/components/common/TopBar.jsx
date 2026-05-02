import React, { useRef, useState, useEffect } from 'react';
import Button from './Button';
import { useAuth } from '../../context/AuthContext';
import UserProfile from './UserProfile';
import OTPLogin from '../auth/OTPLogin';

const TopBar = ({
  showBackButton,
  onBackClick,
  title,
  showAuthButtons,
  isChatScreen,
  isChatSidebarOpen,
  currentScreen,
  onProfileClick,
  user,
  isHomePage,
  isAboutUsPage,
  isPricingPage,
  isShowingComparisonScreen,
  isDirectChatAccess,
  onFeatureIconClick,
  showCloseButton,
  onCloseClick,
  isMenuSidePanelOpen,
  showPolicyFeaturesDropdown,
  setShowPolicyFeaturesDropdown,
  onDesktopFeatureClick,
  onChatPolicyFeaturesClick,
  onToggleChatHistorySidebar,
  onMobilePolicyFeaturesClick,
  onAboutUsClick,
  onHomeClick,
  onPricingClick,
  onFaqClick,
  onLogout,
  onLoginSuccess,
}) => {
  const headerRef = useRef();
  const [showLoginModal, setShowLoginModal] = useState(false);
  const [showMobileMenu, setShowMobileMenu] = useState(false);
  const { isAuthenticated } = useAuth();

  // Close mobile menu on escape key
  useEffect(() => {
    if (!showMobileMenu) return;

    const handleKeyDown = (e) => {
      if (e.key === 'Escape') setShowMobileMenu(false);
    };

    window.addEventListener('keydown', handleKeyDown);

    return () => {
      window.removeEventListener('keydown', handleKeyDown);
    };
  }, [showMobileMenu]);

  return (
    <>
    <div
      ref={headerRef}
      className={`fixed top-0 left-0 right-0 backdrop-blur-xl bg-white border-b border-gray-200 shadow-sm text-sm text-gray-800 flex items-center justify-between z-50 w-full transition-all duration-300 ${
        isChatScreen ? 'h-12 px-3' : 'h-14 px-3 sm:px-6'
      }`}
      aria-label="Top navigation"
    >
    <div className="flex items-center">
      {isChatScreen && (
        <Button
          onClick={onToggleChatHistorySidebar}
          className="p-2.5 mr-1 text-gray-700 hover:bg-gray-100 rounded-lg transition-all duration-200 min-w-[44px] min-h-[44px] flex items-center justify-center"
          aria-label="Toggle chat history"
        >
          <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </Button>
      )}

      {isChatScreen && !isChatSidebarOpen && showBackButton && (
        <Button
          onClick={onBackClick}
          className="p-2.5 mr-1 text-gray-700 hover:bg-gray-100 rounded-lg transition-all duration-200 min-w-[44px] min-h-[44px] flex items-center justify-center"
          aria-label="Go back"
        >
          <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
          </svg>
        </Button>
      )}

      <div className="flex items-baseline">
        {isChatScreen ? (
          <>
            <img src="/polysee-logo.png" alt="Polysee" className="h-7 sm:h-8" />
            <span className="text-xs text-cyan-200 ml-1 hidden sm:inline"></span>
          </>
        ) : title ? (
          <span className="text-sm sm:text-base font-medium text-gray-800 flex-grow">{title}</span>
        ) : (
          <img src="/polysee-logo.png" alt="Polysee" className="h-8 sm:h-9" />
        )}
      </div>
    </div>

    <div className="flex items-center space-x-1 sm:space-x-2 ml-auto">
      {/* Desktop Navigation Links */}
      {isChatScreen && (
        <div className="hidden sm:flex items-center mr-2">
          <Button
            onClick={onChatPolicyFeaturesClick}
            className="flex items-center h-9 bg-cyan-600 text-white px-3 rounded-full hover:bg-cyan-700 shadow-md font-medium transition-all duration-200 text-sm"
            aria-label="Policy Features"
          >
            <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4 mr-1.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a4 4 0 11-8 0v2m8-2a4 4 0 108 0v2M5 19l2-2m-2 2l-2-2m7-10l-2-2m2 2l2-2" />
            </svg>
            <span className="text-sm">Policy Features</span>
          </Button>
        </div>
      )}
      
      {/* Desktop: Show individual nav buttons */}
      <div className="hidden sm:flex items-center space-x-2">
        {isHomePage && onFaqClick && (
          <Button
            onClick={onFaqClick}
            className="px-4 py-2 text-gray-700 hover:bg-gray-100 rounded-lg transition-all duration-200 text-sm font-medium min-h-[44px]"
            aria-label="FAQ"
          >
            FAQ
          </Button>
        )}
        {!isChatScreen && onPricingClick && (
          <Button
            onClick={onPricingClick}
            className="px-4 py-2 text-gray-700 hover:bg-gray-100 rounded-lg transition-all duration-200 text-sm font-medium min-h-[44px]"
            aria-label="Pricing"
          >
            Pricing
          </Button>
        )}
        {!isChatScreen && ((isAboutUsPage || isPricingPage) ? onHomeClick : onAboutUsClick) && (
          <Button
            onClick={(isAboutUsPage || isPricingPage) ? onHomeClick : onAboutUsClick}
            className="px-4 py-2 text-gray-700 hover:bg-gray-100 rounded-lg transition-all duration-200 text-sm font-medium min-h-[44px]"
            aria-label={(isAboutUsPage || isPricingPage) ? "Home" : "About Us"}
          >
            {(isAboutUsPage || isPricingPage) ? "Home" : "About Us"}
          </Button>
        )}
      </div>

      {/* Mobile: Hamburger menu for non-chat screens */}
      {!isChatScreen && (
        <Button
          onClick={() => setShowMobileMenu(!showMobileMenu)}
          className="sm:hidden p-2.5 text-gray-700 hover:bg-gray-100 rounded-lg transition-all duration-200 min-w-[44px] min-h-[44px] flex items-center justify-center"
          aria-label="Open menu"
        >
          <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </Button>
      )}

      {/* Mobile: Policy Features button for chat screen */}
      {isChatScreen && onMobilePolicyFeaturesClick && (
        <Button
          onClick={onMobilePolicyFeaturesClick}
          className="sm:hidden p-1.5 bg-cyan-600 text-white rounded-md hover:bg-cyan-700 font-semibold flex items-center shadow-sm transition-all duration-200 min-w-[32px] min-h-[32px]"
          aria-label="Policy Features"
        >
          <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
          </svg>
        </Button>
      )}
      
      {/* Authentication: Show UserProfile if logged in, else show Login button */}
      {isAuthenticated ? (
        <UserProfile onLogout={onLogout} />
      ) : showAuthButtons && (
        <Button
          onClick={() => setShowLoginModal(true)}
          className="px-3 py-2 sm:px-4 text-gray-700 hover:bg-gray-100 rounded-lg transition-all duration-200 text-xs sm:text-sm font-medium min-h-[44px]"
          aria-label="Login"
        >
          Login
        </Button>
      )}
    </div>
    {showCloseButton && (
      <Button
        onClick={onCloseClick}
        className="fixed top-[75px] right-4 sm:right-6 p-2 rounded-full transition-all duration-200 z-50 hover:bg-gray-100/80 active:bg-gray-200"
        aria-label="Close panel"
      >
        <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5 text-gray-400 hover:text-gray-600 transition-colors" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
        </svg>
      </Button>
    )}
  </div>

  {/* Mobile Navigation Menu - Slide down from top */}
  {showMobileMenu && !isChatScreen && (
    <>
      {/* Backdrop */}
      <div 
        className="fixed inset-0 bg-black/40 z-40 sm:hidden"
        onClick={() => setShowMobileMenu(false)}
      />
      
      {/* Menu Panel */}
      <div className="fixed top-14 left-0 right-0 bg-white shadow-xl z-50 sm:hidden rounded-b-2xl overflow-hidden animate-slideDown">
        <div className="p-2">
          {isHomePage && onFaqClick && (
            <button
              onClick={() => {
                setShowMobileMenu(false);
                onFaqClick();
              }}
              className="w-full flex items-center px-4 py-4 text-gray-700 hover:bg-gray-50 rounded-xl transition-colors min-h-[52px]"
            >
              <svg className="w-5 h-5 mr-3 text-cyan-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <span className="font-medium">FAQ</span>
            </button>
          )}
          
          {onPricingClick && (
            <button
              onClick={() => {
                setShowMobileMenu(false);
                onPricingClick();
              }}
              className="w-full flex items-center px-4 py-4 text-gray-700 hover:bg-gray-50 rounded-xl transition-colors min-h-[52px]"
            >
              <svg className="w-5 h-5 mr-3 text-cyan-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <span className="font-medium">Pricing</span>
            </button>
          )}
          
          {(isAboutUsPage ? onHomeClick : onAboutUsClick) && (
            <button
              onClick={() => {
                setShowMobileMenu(false);
                isAboutUsPage ? onHomeClick() : onAboutUsClick();
              }}
              className="w-full flex items-center px-4 py-4 text-gray-700 hover:bg-gray-50 rounded-xl transition-colors min-h-[52px]"
            >
              <svg className="w-5 h-5 mr-3 text-cyan-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                {isAboutUsPage ? (
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6" />
                ) : (
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                )}
              </svg>
              <span className="font-medium">{isAboutUsPage ? "Home" : "About Us"}</span>
            </button>
          )}
        </div>
        
        {/* Safe area padding for bottom */}
        <div className="h-2 bg-gradient-to-b from-white to-gray-100" />
      </div>
    </>
  )}
  
  {/* OTP Login Modal */}
  {showLoginModal && (
    <OTPLogin
      onClose={() => setShowLoginModal(false)}
      onLoginSuccess={() => {
        setShowLoginModal(false);
        onLoginSuccess?.();
      }}
    />
  )}

  {/* Animation styles */}
  <style jsx>{`
    @keyframes slideDown {
      from {
        opacity: 0;
        transform: translateY(-10px);
      }
      to {
        opacity: 1;
        transform: translateY(0);
      }
    }
    .animate-slideDown {
      animation: slideDown 0.2s ease-out;
    }
  `}</style>
  </>
  );
};

export default TopBar;


