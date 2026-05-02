import toast from 'react-hot-toast';

// Success toast
export const showSuccessToast = (message) => {
  toast.success(message, {
    duration: 4000,
    icon: '✅',
    style: {
      borderRadius: '12px',
      background: '#10b981',
      color: '#fff',
      padding: '16px',
      fontWeight: '500',
    },
  });
};

// Error toast
export const showErrorToast = (message) => {
  toast.error(message, {
    duration: 5000,
    icon: '❌',
    style: {
      borderRadius: '12px',
      background: '#ef4444',
      color: '#fff',
      padding: '16px',
      fontWeight: '500',
    },
  });
};

// Info toast
export const showInfoToast = (message) => {
  toast(message, {
    duration: 4000,
    icon: 'ℹ️',
    style: {
      borderRadius: '12px',
      background: '#3b82f6',
      color: '#fff',
      padding: '16px',
      fontWeight: '500',
    },
  });
};

// Custom toast with custom options
export const showCustomToast = (message, options = {}) => {
  toast(message, {
    duration: 4000,
    ...options,
  });
};

// Loading toast
export const showLoadingToast = (message) => {
  return toast.loading(message, {
    style: {
      borderRadius: '12px',
      background: '#fff',
      color: '#333',
      padding: '16px',
      fontWeight: '500',
    },
  });
};

// Dismiss a toast
export const dismissToast = (toastId) => {
  toast.dismiss(toastId);
};

// Dismiss all toasts
export const dismissAllToasts = () => {
  toast.dismiss();
};

// Promise toast - show loading, then success or error based on promise resolution
export const showPromiseToast = (promise, messages) => {
  return toast.promise(
    promise,
    {
      loading: messages.loading || 'Processing...',
      success: messages.success || 'Success!',
      error: messages.error || 'Something went wrong',
    },
    {
      style: {
        borderRadius: '12px',
        padding: '16px',
        fontWeight: '500',
      },
    }
  );
};
