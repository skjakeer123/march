import { useState, useRef, useCallback } from 'react';

/**
 * Hook for detecting swipe gestures on touch devices
 *
 * @param {Object} options - Configuration options
 * @param {Function} options.onSwipeLeft - Callback when swiping left
 * @param {Function} options.onSwipeRight - Callback when swiping right
 * @param {Function} options.onSwipeUp - Callback when swiping up
 * @param {Function} options.onSwipeDown - Callback when swiping down
 * @param {number} options.threshold - Minimum distance (px) to trigger swipe (default: 50)
 * @param {number} options.velocityThreshold - Minimum velocity to trigger swipe (default: 0.5)
 * @param {boolean} options.preventScrollOnSwipe - Prevent default scroll during horizontal swipe (default: false)
 *
 * @returns {Object} handlers - Touch event handlers to spread on element
 * @returns {boolean} isSwiping - Whether a swipe is in progress
 * @returns {Object} swipeDirection - Current swipe direction and distance
 */
export const useSwipeGesture = ({
  onSwipeLeft,
  onSwipeRight,
  onSwipeUp,
  onSwipeDown,
  threshold = 50,
  velocityThreshold = 0.5,
  preventScrollOnSwipe = false,
} = {}) => {
  const [isSwiping, setIsSwiping] = useState(false);
  const [swipeDirection, setSwipeDirection] = useState({ direction: null, distance: 0 });

  const touchStartRef = useRef({ x: 0, y: 0, time: 0 });
  const isSwipingRef = useRef(false);

  const handleTouchStart = useCallback((e) => {
    const touch = e.touches[0];
    touchStartRef.current = {
      x: touch.clientX,
      y: touch.clientY,
      time: Date.now(),
    };
    isSwipingRef.current = true;
    setIsSwiping(true);
    setSwipeDirection({ direction: null, distance: 0 });
  }, []);

  const handleTouchMove = useCallback((e) => {
    if (!isSwipingRef.current) return;

    const touch = e.touches[0];
    const deltaX = touch.clientX - touchStartRef.current.x;
    const deltaY = touch.clientY - touchStartRef.current.y;

    const isHorizontalSwipe = Math.abs(deltaX) > Math.abs(deltaY);

    // Determine direction
    let direction = null;
    if (isHorizontalSwipe) {
      direction = deltaX > 0 ? 'right' : 'left';
    } else {
      direction = deltaY > 0 ? 'down' : 'up';
    }

    setSwipeDirection({
      direction,
      distance: isHorizontalSwipe ? Math.abs(deltaX) : Math.abs(deltaY),
      deltaX,
      deltaY,
    });

    // Prevent scroll during horizontal swipe if enabled
    if (preventScrollOnSwipe && isHorizontalSwipe && Math.abs(deltaX) > 10) {
      e.preventDefault();
    }
  }, [preventScrollOnSwipe]);

  const handleTouchEnd = useCallback((e) => {
    if (!isSwipingRef.current) return;

    const touch = e.changedTouches[0];
    const deltaX = touch.clientX - touchStartRef.current.x;
    const deltaY = touch.clientY - touchStartRef.current.y;
    const deltaTime = Date.now() - touchStartRef.current.time;

    // Calculate velocity (pixels per millisecond)
    const velocityX = Math.abs(deltaX) / deltaTime;
    const velocityY = Math.abs(deltaY) / deltaTime;

    const isHorizontalSwipe = Math.abs(deltaX) > Math.abs(deltaY);

    // Check if swipe meets threshold or velocity requirements
    if (isHorizontalSwipe) {
      const meetsThreshold = Math.abs(deltaX) > threshold || velocityX > velocityThreshold;
      if (meetsThreshold) {
        if (deltaX > 0 && onSwipeRight) {
          onSwipeRight({ deltaX, deltaY, velocityX, velocityY });
        } else if (deltaX < 0 && onSwipeLeft) {
          onSwipeLeft({ deltaX, deltaY, velocityX, velocityY });
        }
      }
    } else {
      const meetsThreshold = Math.abs(deltaY) > threshold || velocityY > velocityThreshold;
      if (meetsThreshold) {
        if (deltaY > 0 && onSwipeDown) {
          onSwipeDown({ deltaX, deltaY, velocityX, velocityY });
        } else if (deltaY < 0 && onSwipeUp) {
          onSwipeUp({ deltaX, deltaY, velocityX, velocityY });
        }
      }
    }

    // Reset state
    isSwipingRef.current = false;
    setIsSwiping(false);
    setSwipeDirection({ direction: null, distance: 0 });
  }, [onSwipeLeft, onSwipeRight, onSwipeUp, onSwipeDown, threshold, velocityThreshold]);

  const handleTouchCancel = useCallback(() => {
    isSwipingRef.current = false;
    setIsSwiping(false);
    setSwipeDirection({ direction: null, distance: 0 });
  }, []);

  return {
    handlers: {
      onTouchStart: handleTouchStart,
      onTouchMove: handleTouchMove,
      onTouchEnd: handleTouchEnd,
      onTouchCancel: handleTouchCancel,
    },
    isSwiping,
    swipeDirection,
  };
};

export default useSwipeGesture;
