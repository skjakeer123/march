import { useState, useEffect, useMemo, useCallback } from 'react';

// Breakpoints matching Tailwind defaults + custom mobile breakpoints
const BREAKPOINTS = {
  xs: 320,       // Custom: small phones
  mobile: 375,   // Custom: standard phones
  phone: 428,    // Custom: large phones
  sm: 640,       // Tailwind default
  md: 768,       // Tailwind default
  lg: 1024,      // Tailwind default
  xl: 1280,      // Tailwind default
  '2xl': 1536,   // Tailwind default
};

/**
 * Comprehensive responsive hook for mobile optimization
 * Provides current breakpoint, device type flags, and orientation detection
 *
 * @returns {Object} Responsive state object
 * @property {number} width - Current window width
 * @property {number} height - Current window height
 * @property {string} breakpoint - Current breakpoint name (xs, sm, md, lg, xl, 2xl, 3xl)
 * @property {boolean} isMobile - True if width < 640px (lg breakpoint)
 * @property {boolean} isSmallPhone - True if width < 375px (sm breakpoint)
 * @property {boolean} isTablet - True if width >= 640px and < 1024px
 * @property {boolean} isDesktop - True if width >= 1024px
 * @property {boolean} isLandscape - True if width > height
 * @property {boolean} isPortrait - True if height >= width
 * @property {boolean} isXs - True if current breakpoint is xs
 * @property {boolean} isSm - True if current breakpoint is sm
 * @property {boolean} isMd - True if current breakpoint is md
 * @property {boolean} isLg - True if current breakpoint is lg
 * @property {boolean} isXl - True if current breakpoint is xl
 */
export const useResponsive = () => {
  const [windowSize, setWindowSize] = useState(() => {
    if (typeof window !== 'undefined') {
      return {
        width: window.innerWidth,
        height: window.innerHeight,
      };
    }
    return { width: 0, height: 0 };
  });

  const handleResize = useCallback(() => {
    setWindowSize({
      width: window.innerWidth,
      height: window.innerHeight,
    });
  }, []);

  useEffect(() => {
    if (typeof window === 'undefined') return;

    // Ensure we have the correct size on mount
    handleResize();

    // Debounce resize events for performance
    let timeoutId;
    const debouncedResize = () => {
      clearTimeout(timeoutId);
      timeoutId = setTimeout(handleResize, 100);
    };

    window.addEventListener('resize', debouncedResize);
    window.addEventListener('orientationchange', handleResize);

    return () => {
      clearTimeout(timeoutId);
      window.removeEventListener('resize', debouncedResize);
      window.removeEventListener('orientationchange', handleResize);
    };
  }, [handleResize]);

  const breakpoint = useMemo(() => {
    const { width } = windowSize;
    if (width === 0) return 'xs'; // SSR fallback
    if (width < BREAKPOINTS.mobile) return 'xs';
    if (width < BREAKPOINTS.phone) return 'mobile';
    if (width < BREAKPOINTS.sm) return 'phone';
    if (width < BREAKPOINTS.md) return 'sm';
    if (width < BREAKPOINTS.lg) return 'md';
    if (width < BREAKPOINTS.xl) return 'lg';
    if (width < BREAKPOINTS['2xl']) return 'xl';
    return '2xl';
  }, [windowSize.width]);

  const deviceFlags = useMemo(() => {
    const { width, height } = windowSize;
    return {
      // Device type flags based on Tailwind defaults
      isMobile: width > 0 && width < BREAKPOINTS.sm,  // < 640px (phones)
      isSmallPhone: width > 0 && width < BREAKPOINTS.mobile,  // < 375px (very small phones)
      isTablet: width >= BREAKPOINTS.sm && width < BREAKPOINTS.lg,  // 640px - 1024px
      isDesktop: width >= BREAKPOINTS.lg,  // >= 1024px
      isLandscape: width > height,
      isPortrait: height >= width,
      // Breakpoint flags
      isXs: breakpoint === 'xs',
      isMobileBreakpoint: breakpoint === 'mobile',
      isPhoneBreakpoint: breakpoint === 'phone',
      isSm: breakpoint === 'sm',
      isMd: breakpoint === 'md',
      isLg: breakpoint === 'lg',
      isXl: breakpoint === 'xl',
    };
  }, [windowSize, breakpoint]);

  return {
    width: windowSize.width,
    height: windowSize.height,
    breakpoint,
    ...deviceFlags,
  };
};

export default useResponsive;
