import React, { useState, useEffect } from 'react';
import ReactDOM from 'react-dom';
import { useAuth } from '../../context/AuthContext';

const UserProfile = ({ onLogout }) => {
  const [showMenu, setShowMenu] = useState(false);
  const [isMobile, setIsMobile] = useState(false);
  
  // Detect mobile vs desktop for animation
  useEffect(() => {
    const checkMobile = () => {
      setIsMobile(window.innerWidth < 640);
    };
    
    checkMobile();
    window.addEventListener('resize', checkMobile);
    return () => window.removeEventListener('resize', checkMobile);
  }, []);

  // Close menu when pressing Escape key
  useEffect(() => {
    if (!showMenu) return;

    const handleKeyDown = (e) => {
      if (e.key === 'Escape') {
        setShowMenu(false);
      }
    };

    window.addEventListener('keydown', handleKeyDown);

    return () => {
      window.removeEventListener('keydown', handleKeyDown);
    };
  }, [showMenu]);
  const { user: contextUser, logout, isSubscribed, questionCount } = useAuth();

  // Handle potential nested user structure (contextUser.user) or flat structure
  const user = contextUser?.user || contextUser;

  if (!user) return null;

  const formatPhone = (phone) => {
    if (!phone) return '';
    return `+91 ${phone.slice(0, 5)} ${phone.slice(5)}`;
  };

  const getSubscriptionBadge = () => {
    if (!isSubscribed) {
      return (
        <span className="px-2 py-0.5 bg-gray-200 text-gray-700 text-xs rounded-full">
          Free
        </span>
      );
    }

    return (
      <span className="px-2 py-0.5 bg-gradient-to-r from-cyan-500 to-blue-500 text-white text-xs rounded-full">
        Premium
      </span>
    );
  };

  return (
    <div className="relative">
      <button
        onClick={() => setShowMenu(!showMenu)}
        className="flex items-center justify-center p-2 rounded-full hover:bg-white/20 transition-all duration-200"
        aria-label="User menu"
      >
        <div className="w-9 h-9 rounded-full bg-gradient-to-br from-cyan-400 to-blue-500 flex items-center justify-center text-white shadow-lg">
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
          </svg>
        </div>
      </button>

      {/* 
        Use React Portal to render the menu at document.body level.
        This escapes the TopBar's stacking context (z-50) and ensures
        the menu appears correctly on mobile (bottom sheet) and desktop (dropdown).
      */}
      {showMenu && ReactDOM.createPortal(
        <>
          {/* Backdrop - covers entire screen */}
          <div
            className="fixed inset-0 z-[9998] bg-black/40 sm:bg-black/0"
            onClick={() => setShowMenu(false)}
          />

          {/* 
            Responsive positioning:
            - Mobile: Fixed bottom sheet that slides up from bottom
            - Desktop: Fixed dropdown positioned at top-right, appears from profile icon
            Using z-[9999] to ensure it's above everything including TopBar
          */}
          <div className={`
            fixed z-[9999] bg-white overflow-hidden shadow-2xl
            ${isMobile 
              ? 'inset-x-0 bottom-0 rounded-t-2xl max-h-[85vh] animate-slideUp' 
              : 'right-4 top-16 w-72 rounded-xl border border-gray-200 max-h-[500px] animate-dropdownFromIcon'
            }
          `}>
            {/* Drag Handle - Mobile only (hidden on sm: and above) */}
            <div className="flex justify-center pt-3 pb-1 sm:hidden">
              <div className="w-10 h-1 bg-gray-300 rounded-full" />
            </div>

            {/* Header */}
            <div className="p-4 bg-gradient-to-r from-cyan-600 to-blue-600 text-white relative">
              {/* Close Button */}
              <button
                onClick={() => setShowMenu(false)}
                className="absolute top-3 right-3 p-2 rounded-full transition-all duration-200 hover:bg-white/20 active:bg-white/30 min-w-[44px] min-h-[44px] flex items-center justify-center"
                aria-label="Close menu"
              >
                <svg className="w-5 h-5 text-white/80 hover:text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
              
              <div className="flex items-center space-x-3">
                <div className="w-14 h-14 sm:w-12 sm:h-12 rounded-full bg-white/20 backdrop-blur-sm flex items-center justify-center text-white font-bold text-xl sm:text-lg">
                  {user.name ? user.name.charAt(0).toUpperCase() : user.phone?.charAt(0) || 'U'}
                </div>
                <div>
                  {user.name && (
                    <div className="font-semibold text-lg sm:text-base">{user.name}</div>
                  )}
                  <div className={`${user.name ? 'text-sm opacity-80' : 'font-semibold text-lg sm:text-base'}`}>{formatPhone(user.phone)}</div>
                  <div className="flex items-center gap-2 mt-0.5">
                    <span className="text-sm opacity-90">
                      {isSubscribed ? 'Premium Plan (Unlimited)' : 'Free Plan'}
                    </span>
                    {user.gender && (
                      <span className="text-xs bg-white/20 px-2 py-0.5 rounded-full">
                        {user.gender}
                      </span>
                    )}
                  </div>
                </div>
              </div>
            </div>

            {/* Stats - only show for free plan */}
            {!isSubscribed && (
              <div className="p-4 border-b border-gray-100">
                <div className="flex items-center justify-center gap-1 text-sm text-gray-600">
                  <span className="font-semibold text-gray-800">{10 - questionCount}</span>
                  <span>questions remaining</span>
                </div>
              </div>
            )}

            {/* Menu Items - Larger touch targets on mobile */}
            <div className="p-2">
              {!isSubscribed && (
                <button
                  onClick={() => {
                    setShowMenu(false);
                    window.dispatchEvent(new CustomEvent('openPaymentModal', { detail: { reason: 'upgrade' } }));
                  }}
                  className="w-full flex items-center space-x-3 px-4 py-4 sm:py-3 rounded-xl sm:rounded-lg hover:bg-gradient-to-r hover:from-cyan-50 hover:to-blue-50 transition-all duration-200 group min-h-[52px]"
                >
                  <svg className="w-6 h-6 sm:w-5 sm:h-5 text-cyan-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                  </svg>
                  <div className="text-left flex-1">
                    <div className="text-base sm:text-sm font-medium text-gray-800 group-hover:text-cyan-600">
                      Upgrade to Premium
                    </div>
                    <div className="text-sm sm:text-xs text-gray-500">Unlock all features</div>
                  </div>
                </button>
              )}

              <button
                onClick={() => {
                  setShowMenu(false);
                  window.dispatchEvent(new CustomEvent('openProfileModal'));
                }}
                className="w-full flex items-center space-x-3 px-4 py-4 sm:py-3 rounded-xl sm:rounded-lg hover:bg-gray-50 transition-all duration-200 min-h-[52px]"
              >
                <svg className="w-6 h-6 sm:w-5 sm:h-5 text-gray-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
                </svg>
                <span className="text-base sm:text-sm font-medium text-gray-700">View Profile</span>
              </button>

              {/* Prompt Editor - Premium only */}
              {isSubscribed && (
                <button
                  onClick={() => {
                    setShowMenu(false);
                    window.dispatchEvent(new CustomEvent('navigateToPromptEditor'));
                  }}
                  className="w-full flex items-center space-x-3 px-4 py-4 sm:py-3 rounded-xl sm:rounded-lg hover:bg-purple-50 transition-all duration-200 min-h-[52px]"
                >
                  <svg className="w-6 h-6 sm:w-5 sm:h-5 text-purple-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
                  </svg>
                  <div className="text-left flex-1">
                    <div className="text-base sm:text-sm font-medium text-gray-800">Prompt Editor</div>
                    <div className="text-sm sm:text-xs text-gray-500">Customize AI prompts</div>
                  </div>
                  <span className="px-2 py-0.5 text-xs font-medium bg-purple-100 text-purple-700 rounded-full">
                    Beta
                  </span>
                </button>
              )}

              <button
                onClick={() => {
                  setShowMenu(false);
                  logout();
                  // Navigate to home after logout
                  if (onLogout) {
                    onLogout();
                  }
                }}
                className="w-full flex items-center space-x-3 px-4 py-4 sm:py-3 rounded-xl sm:rounded-lg hover:bg-red-50 transition-all duration-200 text-red-600 min-h-[52px]"
              >
                <svg className="w-6 h-6 sm:w-5 sm:h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
                </svg>
                <span className="text-base sm:text-sm font-medium">Logout</span>
              </button>
            </div>

            {/* Subscription Info */}
            {isSubscribed && (user.subscription?.expiresAt || user.user?.premium_expiry_date) && (
              <div className="p-4 bg-gray-50 border-t border-gray-100">
                <div className="text-xs text-gray-600 text-center">
                  Subscription expires on{' '}
                  <span className="font-semibold">
                    {new Date(user.subscription?.expiresAt || user.user?.premium_expiry_date).toLocaleDateString()}
                  </span>
                </div>
              </div>
            )}

            {/* Safe area padding for mobile (hidden on desktop) */}
            <div className="h-6 bg-white sm:hidden" />
          </div>

          {/* Animation styles - injected into portal */}
          <style>{`
            @keyframes slideUp {
              from {
                opacity: 0;
                transform: translateY(100%);
              }
              to {
                opacity: 1;
                transform: translateY(0);
              }
            }
            @keyframes dropdownFromIcon {
              from {
                opacity: 0;
                transform: scale(0.95) translateY(-8px);
                transform-origin: top right;
              }
              to {
                opacity: 1;
                transform: scale(1) translateY(0);
                transform-origin: top right;
              }
            }
            .animate-slideUp {
              animation: slideUp 0.3s ease-out;
            }
            .animate-dropdownFromIcon {
              animation: dropdownFromIcon 0.2s ease-out;
              transform-origin: top right;
            }
          `}</style>
        </>,
        document.body
      )}
    </div>
  );
};

export default UserProfile;
