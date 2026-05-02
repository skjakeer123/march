import React, { useEffect } from 'react';
import { createPortal } from 'react-dom';

const SIZE_MAP = {
  sm: 'max-w-sm',
  md: 'max-w-lg',
  lg: 'max-w-3xl',
  xl: 'max-w-5xl',
};

const Modal = ({
  isOpen,
  onClose,
  children,
  size = 'md',
  className = '',
  contentClassName = 'p-6',
  showCloseButton = true,
  closeButtonAriaLabel = 'Close dialog',
}) => {
  useEffect(() => {
    if (!isOpen) {
      return undefined;
    }

    const handleKeyDown = (event) => {
      if (event.key === 'Escape') {
        onClose?.(event);
      }
    };

    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) {
    return null;
  }

  return createPortal(
    <div
      className={`fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm px-4 ${className}`}
      role="dialog"
      aria-modal="true"
      onClick={onClose}
    >
      <div 
        className={`relative w-full bg-white rounded-2xl shadow-2xl ${SIZE_MAP[size] || SIZE_MAP.md}`}
        onClick={(e) => e.stopPropagation()}
      >
        {showCloseButton && (
          <button
            type="button"
            onClick={onClose}
            className="absolute top-4 right-4 p-2 backdrop-blur-md bg-white/60 hover:bg-white/80 rounded-full text-gray-900 hover:text-black shadow-lg hover:shadow-xl transition-all duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 focus-visible:ring-cyan-500"
            aria-label={closeButtonAriaLabel}
          >
            <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        )}
        <div className={contentClassName}>{children}</div>
      </div>
    </div>,
    document.body
  );
};

export default Modal;


