import React from 'react';

const LoadingSpinner = ({
  message = 'Loading...',
  className = '',
  spinnerClassName = 'h-5 w-5 border-b-2 border-white',
  showMessage = true,
}) => (
  <div className={`flex items-center gap-2 ${className}`} role="status" aria-live="polite">
    <div className={`animate-spin rounded-full ${spinnerClassName}`} />
    {showMessage && message ? <span>{message}</span> : null}
  </div>
);

export default LoadingSpinner;


