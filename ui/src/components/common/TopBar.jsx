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
  onToggleChatHistorySidebar,
  onAboutUsClick,
  onHomeClick,
  onPricingClick,
  onFaqClick,
  onLogout,
  onLoginSuccess,
  onChatPolicyFeaturesClick,
}) => {
  const headerRef = useRef();
  const [showLoginModal, setShowLoginModal] = useState(false);
  const [showMobileMenu, setShowMobileMenu] = useState(false);
  const { isAuthenticated } = useAuth();

  useEffect(() => {
    if (!showMobileMenu) return;
    const handleKeyDown = (e) => {
      if (e.key === 'Escape') setShowMobileMenu(false);
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [showMobileMenu]);

  return (
    <>
      <div
        ref={headerRef}
        className={`fixed top-0 left-0 right-0 bg-white border-b shadow-sm flex items-center justify-between z-50 ${
          isChatScreen ? 'h-12 px-3' : 'h-14 px-6'
        }`}
      >

        {/* LEFT SIDE */}
        <div className="flex items-center space-x-2">

          {/* ☰ MENU ICON */}
          {isChatScreen && (
            <button
              onClick={onToggleChatHistorySidebar}
              className="p-2 rounded-lg hover:bg-gray-100 transition"
            >
              <svg
                xmlns="http://www.w3.org/2000/svg"
                className="h-5 w-5"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
                strokeWidth={2}
              >
                <path strokeLinecap="round" strokeLinejoin="round" d="M4 6h16M4 12h16M4 18h16" />
              </svg>
            </button>
          )}

          {/* ← BACK ICON */}
          {isChatScreen && showBackButton && (
            <button
              onClick={onBackClick}
              className="p-2 rounded-lg hover:bg-gray-100 transition flex items-center justify-center hover:scale-105 active:scale-95"
            >
              <svg
                xmlns="http://www.w3.org/2000/svg"
                className="h-5 w-5"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
                strokeWidth={2}
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  d="M15 19l-7-7 7-7"
                />
              </svg>
            </button>
          )}

          {/* LOGO */}
          <img
            src="/polysee-logo.png"
            alt="logo"
            className="h-8 cursor-pointer hover:opacity-80 transition"
            onClick={onHomeClick}
          />

        </div>

        {/* RIGHT SIDE */}
        <div className="flex items-center space-x-4">

          {/* DESKTOP NAVBAR */}
          {!isChatScreen && (
            <div className="hidden sm:flex items-center space-x-4">

              <button
                onClick={onHomeClick}
                className="px-4 py-2 rounded-lg text-sm text-gray-700 hover:bg-gray-100 hover:text-cyan-600 transition"
              >
                Home
              </button>

              <button
                onClick={onFaqClick}
                className="px-4 py-2 rounded-lg text-sm text-gray-700 hover:bg-gray-100 hover:text-cyan-600 transition"
              >
                FAQ
              </button>

              <button
                onClick={onPricingClick}
                className="px-4 py-2 rounded-lg text-sm text-gray-700 hover:bg-gray-100 hover:text-cyan-600 transition"
              >
                Pricing
              </button>

              <button
                onClick={onAboutUsClick}
                className="px-4 py-2 rounded-lg text-sm text-gray-700 hover:bg-gray-100 hover:text-cyan-600 transition"
              >
                About
              </button>

            </div>
          )}

          {/* MOBILE MENU BUTTON */}
          {!isChatScreen && (
            <button
              onClick={() => setShowMobileMenu(!showMobileMenu)}
              className="sm:hidden p-2 rounded-lg hover:bg-gray-100"
            >
              ☰
            </button>
          )}

          {isChatScreen && onChatPolicyFeaturesClick && (
            <button
              onClick={onChatPolicyFeaturesClick}
              className="hidden sm:flex h-9 px-4 bg-gradient-to-r from-cyan-600 to-blue-600 text-white rounded-full hover:from-cyan-700 hover:to-blue-700 transition-colors duration-200 text-sm font-semibold items-center"
              aria-label="Policy Features"
            >
              Policy Features
            </button>
          )}

          {/* AUTH */}
          {isAuthenticated ? (
            <UserProfile onLogout={onLogout} />
          ) : (
            showAuthButtons && (
              <button
                onClick={() => setShowLoginModal(true)}
                className="px-4 py-2 rounded-lg text-sm text-gray-700 hover:bg-gray-100 transition"
              >
                Login
              </button>
            )
          )}
        </div>
      </div>

      {/* MOBILE MENU */}
      {showMobileMenu && !isChatScreen && (
        <div className="fixed top-14 left-0 right-0 bg-white shadow-md sm:hidden z-50">

          <button
            onClick={onHomeClick}
            className="w-full px-4 py-4 text-left text-gray-700 hover:bg-gray-50"
          >
            Home
          </button>

          <button
            onClick={onFaqClick}
            className="w-full px-4 py-4 text-left text-gray-700 hover:bg-gray-50"
          >
            FAQ
          </button>

          <button
            onClick={onPricingClick}
            className="w-full px-4 py-4 text-left text-gray-700 hover:bg-gray-50"
          >
            Pricing
          </button>

          <button
            onClick={onAboutUsClick}
            className="w-full px-4 py-4 text-left text-gray-700 hover:bg-gray-50"
          >
            About
          </button>

        </div>
      )}

      {/* LOGIN MODAL */}
      {showLoginModal && (
        <OTPLogin
          onClose={() => setShowLoginModal(false)}
          onLoginSuccess={() => {
            setShowLoginModal(false);
            onLoginSuccess?.();
          }}
        />
      )}
    </>
  );
};

export default TopBar;