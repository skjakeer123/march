import { useState, useEffect, useRef } from 'react';

const TRANSLATE_BUFFER = 30; // in pixels
const QUERY_NAME = '(prefers-reduced-motion: no-preference)';

export const useStickyHeader = ({ elRef }) => {
  const [prefersReducedMotion, setPrefersReducedMotion] = useState(true);

  const scrollRef = useRef({
    prevScrollTop: 0,
    animation: undefined,
  });

  const getScrollDistance = ({ scrollY }) => {
    const { prevScrollTop } = scrollRef.current;
    return scrollY - prevScrollTop;
  };

  const getHeaderTopValue = () => {
    const headerPosition = elRef.current?.getBoundingClientRect();
    return headerPosition?.top ?? 0;
  };

  const calculateTranslateValue = ({ headerTop, scrollDistance }) => {
    const navHeight = (elRef.current?.offsetHeight || 0) + TRANSLATE_BUFFER;
    return Math.max(
      Math.min(
        headerTop + (scrollDistance < 0 ? Math.abs(scrollDistance) : -Math.abs(scrollDistance)),
        0,
      ),
      -navHeight,
    );
  };

  const onTranslate = () => {
    scrollRef.current.animation = requestAnimationFrame(() => {
      const curScrollTop = window.scrollY;
      const scrollDistance = getScrollDistance({ scrollY: curScrollTop });
      const headerTop = getHeaderTopValue();
      const translateAmount = calculateTranslateValue({
        headerTop,
        scrollDistance,
      });

      if (elRef.current) {
        elRef.current.style.transform = `translateY(${translateAmount}px)`;
      }

      scrollRef.current.prevScrollTop = curScrollTop;
    });
  };

  useEffect(() => {
    if (prefersReducedMotion) {
      return;
    }
    window.addEventListener('scroll', onTranslate);

    return () => {
      window.removeEventListener('scroll', onTranslate);

      if (scrollRef.current.animation) {
        cancelAnimationFrame(scrollRef.current.animation);
      }
    };
  }, [prefersReducedMotion]);

  useEffect(() => {
    const mediaQueryList = window.matchMedia(QUERY_NAME);

    setPrefersReducedMotion(!mediaQueryList.matches);

    const updateMotionSettings = (event) => {
      setPrefersReducedMotion(!event.matches);
    };

    mediaQueryList.addEventListener('change', updateMotionSettings);

    return () => {
      mediaQueryList.removeEventListener('change', updateMotionSettings);
    };
  }, []);
};
