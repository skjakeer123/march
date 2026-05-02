import { useState, useEffect, useCallback, useRef } from 'react';

/**
 * Custom hook to handle visual viewport changes (especially for mobile keyboard)
 * Returns the current viewport height and whether the keyboard is likely open
 * Also provides onKeyboardOpen callback for components to respond to keyboard events
 */
const useVisualViewport = (onKeyboardChange) => {
  const [viewportHeight, setViewportHeight] = useState(
    typeof window !== 'undefined' ? window.innerHeight : 0
  );
  const [isKeyboardOpen, setIsKeyboardOpen] = useState(false);
  const [keyboardHeight, setKeyboardHeight] = useState(0);
  const wasKeyboardOpenRef = useRef(false);
  const onKeyboardChangeRef = useRef(onKeyboardChange);
  
  // Keep callback ref updated
  useEffect(() => {
    onKeyboardChangeRef.current = onKeyboardChange;
  }, [onKeyboardChange]);

  const handleResize = useCallback(() => {
    if (typeof window === 'undefined') return;

    const visualViewport = window.visualViewport;
    
    if (visualViewport) {
      const newHeight = visualViewport.height;
      const windowHeight = window.innerHeight;
      
      // Keyboard is considered open if visual viewport is significantly smaller than window
      const heightDiff = windowHeight - newHeight;
      const keyboardThreshold = 150; // Keyboard is usually at least 150px
      const keyboardNowOpen = heightDiff > keyboardThreshold;
      
      setViewportHeight(newHeight);
      setIsKeyboardOpen(keyboardNowOpen);
      setKeyboardHeight(keyboardNowOpen ? heightDiff : 0);
      
      // Call callback when keyboard state changes
      if (keyboardNowOpen !== wasKeyboardOpenRef.current) {
        wasKeyboardOpenRef.current = keyboardNowOpen;
        if (onKeyboardChangeRef.current) {
          onKeyboardChangeRef.current(keyboardNowOpen, keyboardNowOpen ? heightDiff : 0);
        }
      }
    } else {
      // Fallback for browsers without visualViewport API
      setViewportHeight(window.innerHeight);
    }
  }, []);

  useEffect(() => {
    if (typeof window === 'undefined') return;

    const visualViewport = window.visualViewport;

    // Initial measurement
    handleResize();

    if (visualViewport) {
      visualViewport.addEventListener('resize', handleResize);
      visualViewport.addEventListener('scroll', handleResize);
    }

    // Also listen to window resize as fallback
    window.addEventListener('resize', handleResize);

    return () => {
      if (visualViewport) {
        visualViewport.removeEventListener('resize', handleResize);
        visualViewport.removeEventListener('scroll', handleResize);
      }
      window.removeEventListener('resize', handleResize);
    };
  }, [handleResize]);

  return {
    viewportHeight,
    isKeyboardOpen,
    keyboardHeight,
  };
};

export default useVisualViewport;

