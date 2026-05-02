import React from 'react';

const Button = React.forwardRef(({ className = '', type = 'button', children, ...props }, ref) => (
  <button
    ref={ref}
    type={type}
    className={`inline-flex items-center justify-center font-medium transition-colors duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 focus-visible:ring-cyan-500 disabled:opacity-60 disabled:cursor-not-allowed ${className}`}
    {...props}
  >
    {children}
  </button>
));

Button.displayName = 'Button';

export default Button;

