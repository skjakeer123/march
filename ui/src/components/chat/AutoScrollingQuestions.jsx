import React, { useEffect, useRef, useState } from 'react';

// AutoScrollingQuestions Component - For both mobile and desktop
const AutoScrollingQuestions = ({ questions, onQuestionClick, shouldScroll }) => {
  const [currentQuestionIndex, setCurrentQuestionIndex] = useState(0);
  const [isPaused, setIsPaused] = useState(false);
  const [touchStartX, setTouchStartX] = useState(0);
  const [touchEndX, setTouchEndX] = useState(0);
  const [isSwiping, setIsSwiping] = useState(false);
  const marqueeRef = useRef(null);
  
  // Auto-scroll suggested questions
  useEffect(() => {
    const interval = setInterval(() => {
      if (!isPaused && shouldScroll) {
        setCurrentQuestionIndex(prev => (prev + 1) % questions.length);
      }
    }, 3000); // Change question every 3 seconds
    
    return () => clearInterval(interval);
  }, [questions.length, isPaused, shouldScroll]);
  
  // Handle touch/mouse start for swipe detection
  const handleStart = (clientX) => {
    setTouchStartX(clientX);
    setIsPaused(true);
    setIsSwiping(false);
  };
  
  // Handle touch/mouse move for swipe detection
  const handleMove = (clientX) => {
    setTouchEndX(clientX);
    setIsSwiping(true);
  };
  
  // Handle touch/mouse end for swipe detection
  const handleEnd = () => {
    if (isSwiping) {
      if (touchStartX - touchEndX > 75) {
        // Swipe left - go to next question
        setCurrentQuestionIndex(prev => (prev + 1) % questions.length);
      } else if (touchEndX - touchStartX > 75) {
        // Swipe right - go to previous question
        setCurrentQuestionIndex(prev => (prev - 1 + questions.length) % questions.length);
      }
    }
    setIsPaused(false);
    setIsSwiping(false);
  };
  
  // Touch event handlers for mobile
  const handleTouchStart = (e) => {
    handleStart(e.targetTouches[0].clientX);
  };
  
  const handleTouchMove = (e) => {
    handleMove(e.targetTouches[0].clientX);
  };
  
  const handleTouchEnd = () => {
    handleEnd();
  };
  
  // Mouse event handlers for desktop
  const handleMouseDown = (e) => {
    handleStart(e.clientX);
  };
  
  const handleMouseMove = (e) => {
    if (isSwiping) {
      handleMove(e.clientX);
    }
  };
  
  const handleMouseUp = () => {
    handleEnd();
  };
  
  return (
    <div className="w-full">
      {/* Mobile version - original behavior */}
      <div className="sm:hidden">
        <div 
          ref={marqueeRef}
          className="h-10 overflow-hidden relative"
          onTouchStart={handleTouchStart}
          onTouchMove={handleTouchMove}
          onTouchEnd={handleTouchEnd}
          onMouseDown={handleMouseDown}
          onMouseMove={handleMouseMove}
          onMouseUp={handleMouseUp}
          onMouseEnter={() => setIsPaused(true)}
          onMouseLeave={() => setIsPaused(false)}
        >
          <div 
            className="absolute top-0 left-0 w-full h-full flex items-center justify-center transition-transform duration-1000 ease-in-out"
            style={{ 
              transform: `translateX(-${currentQuestionIndex * (100 / questions.length)}%)`,
              width: `${questions.length * 100}%`,
              transition: 'transform 1000ms ease-in-out'
            }}
          >
            {questions.map((question, index) => (
              <div 
                key={index} 
                className="flex-shrink-0 flex items-center justify-center px-2"
                style={{ width: `${100 / questions.length}%` }}
              >
                <button
                  onClick={() => {
                    onQuestionClick(question);
                  }}
                  className="h-10 inline-flex items-center justify-center text-xs text-cyan-800 px-4 transition-colors duration-200 whitespace-nowrap overflow-hidden text-ellipsis bg-cyan-100 hover:bg-cyan-200 rounded-full"
                  aria-label={`Ask: ${question}`}
                >
                  {question}
                </button>
              </div>
            ))}
          </div>
        </div>
        
        {/* Swipe indicators */}
        <div className="flex justify-center mt-1 space-x-1">
          {questions.map((_, index) => (
            <div 
              key={index} 
              className={`w-2 h-2 rounded-full ${index === currentQuestionIndex ? 'bg-gray-600' : 'bg-gray-300'}`}
            />
          ))}
        </div>
      </div>
      
      {/* Desktop version - continuous scrolling like ants */}
      <div className="hidden sm:block">
        <div className="h-10 overflow-hidden relative group">
          <div
            className="absolute top-0 left-0 h-full flex items-center whitespace-nowrap"
            style={{
              animation: shouldScroll ? 'marquee 30s linear infinite' : 'none'
            }}
          >
            {questions.map((question, index) => (
              <button
                key={index}
                onClick={() => onQuestionClick(question)}
                className="mx-2 h-10 inline-flex items-center justify-center text-xs text-cyan-800 px-4 transition-colors duration-200 whitespace-nowrap overflow-hidden text-ellipsis bg-cyan-100 hover:bg-cyan-200 rounded-full"
                aria-label={`Ask: ${question}`}
              >
                {question}
              </button>
            ))}
            {/* Duplicate for seamless loop */}
            {questions.map((question, index) => (
              <button
                key={`dup-${index}`}
                onClick={() => onQuestionClick(question)}
                className="mx-2 h-10 inline-flex items-center justify-center text-xs text-cyan-800 px-4 transition-colors duration-200 whitespace-nowrap overflow-hidden text-ellipsis bg-cyan-100 hover:bg-cyan-200 rounded-full"
                aria-label={`Ask: ${question}`}
              >
                {question}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

export default AutoScrollingQuestions;
