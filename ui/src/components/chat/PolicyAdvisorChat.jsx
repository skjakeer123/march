import React, { useEffect, useRef, useState, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Send, Plus, AlertTriangle, Grid3x3, Paperclip, Lightbulb } from 'lucide-react';
import AutoScrollingQuestions from "./AutoScrollingQuestions";
import PolicyFeaturesFullScreenDropdown from "./PolicyFeaturesFullScreenDropdown";
import PolicyFeaturesPanel from "./PolicyFeaturesPanel";
import MenuSidePanel from "./MenuSidePanel";
import ChatHistorySidebar from "./ChatHistorySidebar";
import PolicyComparisonSidePanel from "./PolicyComparisonModern";
import PaymentModalForCompare from "./PaymentModalForCompare";
import RazorpayPayment from "../payment/RazorpayPayment";
import PolicyCard from "../policy/PolicyCard";
import useWindowWidth from "../../hooks/useWindowWidth";
import useVisualViewport from "../../hooks/useVisualViewport";
import { POLICY_FEATURES as policyFeatures } from "../../utils/constants";

// PolicyAdvisorChat Component - Modified for split-screen view
const PolicyAdvisorChat = ({ 
  messages, 
  onSendMessage, 
  initialBotMessageText, 
  onMenuClick,
  selectedPolicyType,
  setSelectedPolicyType,
  policiesToCompare,
  onClearComparison,
  onInitiateSelectedComparison,
  onCompareClick,
  initialPolicyForChat,
  onPolicyNameClick,
  onBackToHome,
  onGetAdvice,
  onUploadDocument,
  comparisonFeedback,
  showMenuSidePanel,
  setShowMenuSidePanel,
  onPaymentScreenClick,
  showSingleComparison,
  setShowSingleComparison,
  onFeatureClick,
  expandedFeatureCategory,
  policiesData,  // Add policiesData prop
  setExpandedFeatureCategory,
  showChatPolicyFeaturesDropdown,
  setShowChatPolicyFeaturesDropdown,
  floatingPolicy, // New prop for floating policy button
  onFloatingPolicyClick, // New prop for floating policy button click
  showPaymentModal, // New prop for payment modal
  setShowPaymentModal, // New prop setter for payment modal
  setPoliciesToCompare, // New prop to update policies to compare
  showComparePaymentModal, // New prop for compare payment modal
  setShowComparePaymentModal, // New prop setter for compare payment modal
  onComparePaymentOptionSelected, // New prop for handling compare payment option selection
  hasSeenComparePaymentModal, // New prop to track if user has seen compare payment modal
  setHasSeenComparePaymentModal, // New prop setter for hasSeenComparePaymentModal
  showChatHistorySidebar, // New prop for chat history sidebar
  setShowChatHistorySidebar, // New prop setter for chat history sidebar
  chatHistories, // New prop for chat histories
  currentChatId, // New prop for current chat ID
  onSelectChat, // New prop for selecting a chat
  onStartNewChat, // New prop for starting a new chat
  user, // New prop for user details
  onProfileClick, // New prop for profile click handler
  onMobilePolicyFeaturesClick, // New prop for mobile policy features button click
  showComparisonSidePanel,
  setShowComparisonSidePanel,
  onChatWithPolicies,
  prefillMessage,
  setPrefillMessage,
  onOpenGeneralChat,
  onDeleteChat,
  onClearAllChats,
}) => {
  const [inputMessage, setInputMessage] = useState('');
  const chatEndRef = React.useRef(null);
  const messagesContainerRef = React.useRef(null);
  const [showPolicyListingInChat, setShowPolicyListingInChat] = useState(false);
  const [showTipTooltip, setShowTipTooltip] = useState(false);
  const [showInfoTooltip, setShowInfoTooltip] = useState(false);

  // State for expanded questions
  const [expandedQuestion, setExpandedQuestion] = useState(null);
  // State for policy features dropdown
  const [showPolicyFeaturesDropdown, setShowPolicyFeaturesDropdown] = useState(false);
  
  // State for selected feature category name
  const [selectedFeatureCategoryName, setSelectedFeatureCategoryName] = useState('');
  
  // State for feature dropdown visibility
  const [featureDropdowns, setFeatureDropdowns] = useState({
    must: false,
    good: false,
    very: false
  });
  
  // State for controlling suggested questions scrolling
  const [shouldScrollQuestions, setShouldScrollQuestions] = useState(true); // Changed to true by default
  
  // State for tracking input focus (keyboard open)
  const [isInputFocused, setIsInputFocused] = useState(false);

  // State for mobile header minimize on scroll
  const [headerMinimized, setHeaderMinimized] = useState(false);
  
  // Ref for the input element to scroll it into view
  const inputRef = useRef(null);
  
  // Get window width for responsive behavior
  const windowWidth = useWindowWidth();
  
  // Additional check for mobile mode to ensure reliability
  const isMobile = windowWidth < 640 && windowWidth !== 0;
  
  // Scroll input into view - this ensures the input is visible above the keyboard
  const scrollInputIntoView = useCallback(() => {
    if (inputRef.current) {
      // Use scrollIntoView on the input element itself
      // This is more reliable than scrolling to chatEndRef
      inputRef.current.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  }, []);
  
  // Callback for when keyboard opens/closes
  const handleKeyboardChange = useCallback((keyboardOpen, height) => {
    if (keyboardOpen && isInputFocused && isMobile) {
      // Keyboard just opened - scroll input into view
      // Small delay to ensure the viewport has resized
      setTimeout(() => {
        scrollInputIntoView();
      }, 50);
    }
  }, [isInputFocused, isMobile, scrollInputIntoView]);
  
  // Get visual viewport info for keyboard handling
  const { isKeyboardOpen, viewportHeight } = useVisualViewport(handleKeyboardChange);
  
  // Auto-minimize mobile policy header on scroll
  useEffect(() => {
    const container = messagesContainerRef.current;
    if (!container || !isMobile) return;

    const handleScroll = () => {
      setHeaderMinimized(container.scrollTop > 30);
    };

    container.addEventListener('scroll', handleScroll, { passive: true });
    return () => container.removeEventListener('scroll', handleScroll);
  }, [isMobile]);

  // Derive subscription status
  const userSubscription = user?.user?.is_premium ? 'Subscribed' : 'Free';
  
  // Scroll to bottom of messages
  const scrollToBottom = useCallback(() => {
    if (chatEndRef.current) {
      chatEndRef.current.scrollIntoView({ behavior: 'smooth', block: 'end' });
    }
  }, []);

  // Animation variants for messages
  const messageVariants = {
    hidden: { opacity: 0, y: 20, scale: 0.95 },
    visible: {
      opacity: 1,
      y: 0,
      scale: 1,
      transition: {
        type: "spring",
        stiffness: 300,
        damping: 24
      }
    },
    exit: {
      opacity: 0,
      scale: 0.95,
      transition: { duration: 0.2 }
    }
  };

  // Animation for input area
  const inputVariants = {
    focus: { scale: 1.02, transition: { duration: 0.2 } },
    blur: { scale: 1 }
  };

  // Send button animation
  const sendButtonVariants = {
    idle: { scale: 1 },
    hover: { scale: 1.1, rotate: 15 },
    tap: { scale: 0.9, rotate: 0 }
  };

  const floatingButtonLeft = (() => {
    // Keep button at leftmost position to avoid overlap with chat content
    const baseLeft = '1.5rem';

    if (showMenuSidePanel || showPolicyListingInChat) {
      return windowWidth >= 640 ? '1.5rem' : '1rem';
    }

    if (showChatPolicyFeaturesDropdown && windowWidth >= 640) {
      return '2rem';
    }

    if (showComparisonSidePanel || showSingleComparison) {
      return '2.5rem';
    }

    return baseLeft;
  })();
  
  // Toggle question expansion
  const toggleQuestion = (questionId) => {
    if (expandedQuestion === questionId) {
      setExpandedQuestion(null); // Close if already open
    } else {
      setExpandedQuestion(questionId); // Open the clicked question
    }
  };
  
  // Toggle feature dropdown with accordion behavior (only one open at a time)
  const toggleFeatureDropdown = (featureId) => {
    setFeatureDropdowns(prev => {
      const isCurrentlyOpen = prev[featureId];
      // Close all dropdowns first
      const allClosed = {
        must: false,
        good: false,
        very: false
      };
      // Then open the clicked one if it was closed
      return {
        ...allClosed,
        [featureId]: !isCurrentlyOpen
      };
    });
  };
  
  useEffect(() => {
    // Scroll to the bottom of the chat when new messages arrive
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);
  
  // Handle expanded feature category from parent
  useEffect(() => {
    if (expandedFeatureCategory) {
      const feature = policyFeatures.find(f => f.id === expandedFeatureCategory);
      if (feature) {
        setSelectedFeatureCategoryName(feature.title);
        setExpandedQuestion(expandedFeatureCategory);
      }
    }
  }, [expandedFeatureCategory, policyFeatures]);

  // Handle prefillMessage from parent - populate input without sending
  useEffect(() => {
    if (prefillMessage) {
      setInputMessage(prefillMessage);
      // Clear the prefillMessage after using it to prevent re-triggering
      if (setPrefillMessage) {
        setPrefillMessage('');
      }
    }
  }, [prefillMessage, setPrefillMessage]);

  const handleSend = () => {
    if (inputMessage.trim() === '') return;
    onSendMessage(inputMessage, 'user'); // Send user message to App (which will handle Gemini API call)
    setInputMessage('');
    // Bot response is now handled by the App component's handleNewMessage function
  };
  
  // Function to get suggested questions based on context
  const getSuggestedQuestions = () => {
    // If we have policies for comparison
    if (policiesToCompare.length > 0) {
      if (policiesToCompare.length === 1) {
        return [
          `What are the key benefits of "${policiesToCompare[0].name}"?`,
          "How does this policy compare to others?",
          "What exclusions should I be aware of?",
          "Is this policy good for my situation?",
          "What is the claim process for this policy?",
          "Are there any hidden charges I should know about?",
          "How does the renewal process work?",
          "What are the payment options available?",
          "Is there a waiting period for any benefits?",
          "Can I customize this policy based on my needs?"
        ];
      } else if (policiesToCompare.length === 2) {
        return [
          "What are the main differences between these policies?",
          "Which one offers better value for money?",
          "How do their coverage levels compare?",
          "Which policy has better customer reviews?",
          "What are the claim settlement ratios for these policies?",
          "Which policy has more network hospitals/garages?",
          "How do the renewal terms differ between these policies?",
          "Which policy offers better add-on covers?",
          "What are the tax benefits for each of these policies?",
          "Which policy would you recommend for my specific needs?"
        ];
      } else {
        return [
          "Which of these policies offers the best coverage?",
          "How do the premiums compare across these policies?",
          "Are there any significant exclusions I should know about?",
          "Which policy would you recommend for my situation?",
          "What are the claim processes for each of these policies?",
          "Which policy has the highest customer satisfaction rating?",
          "How do the renewal terms differ across these policies?",
          "Which policy offers the most flexibility in customization?",
          "What are the co-payment requirements for each policy?",
          "Which policy has the widest network of service providers?"
        ];
      }
    }
    
    // If we have a selected policy type
    if (selectedPolicyType) {
      switch(selectedPolicyType) {
        case 'Health':
          return [
            "What health coverage options are available?",
            "How do I choose the right health insurance plan?",
            "What factors affect health insurance premiums?",
            "Can you explain deductibles and copays?",
            "What is the difference between individual and family floater plans?",
            "How do pre-existing conditions affect my coverage?",
            "What are the common exclusions in health insurance?",
            "How does the claim process work for health insurance?",
            "What are the tax benefits of health insurance?",
            "How do I find network hospitals near me?"
          ];
        case 'Term':
          return [
            "How much term life insurance do I need?",
            "What factors affect term life insurance premiums?",
            "What's the difference between term and whole life insurance?",
            "How do I choose the right policy term?",
            "What are the different types of term insurance plans?",
            "How do riders enhance my term insurance coverage?",
            "What is the claim settlement process for term insurance?",
            "How does my health affect my term insurance premium?",
            "What are the tax benefits of term insurance?",
            "Can I increase my coverage amount later?"
          ];
        case 'Motor':
          return [
            "What factors affect car insurance premiums?",
            "What coverage options are available?",
            "How do I choose the right deductible?",
            "What discounts are available for car insurance?",
            "What is the difference between comprehensive and third-party insurance?",
            "How does no-claim bonus work in motor insurance?",
            "What are the add-on covers available for motor insurance?",
            "How does the claim process work for motor insurance?",
            "What documents are required for motor insurance claim?",
            "How does my vehicle's age affect my insurance premium?"
          ];
        default:
          return [
            "What types of insurance do I need?",
            "How do I choose the right insurance policy?",
            "What factors affect insurance premiums?",
            "Can you explain the terms and conditions?",
            "What is the importance of insurance in financial planning?",
            "How do I assess my insurance needs?",
            "What are the common mistakes to avoid when buying insurance?",
            "How often should I review my insurance policies?",
            "What is the role of an insurance advisor?",
            "How do I compare different insurance policies effectively?"
          ];
      }
    }
    
    // Default questions if no specific context
    return [
      "What types of insurance do I need?",
      "How do I choose the right insurance policy?",
      "What factors affect insurance premiums?",
      "Can you explain the terms and conditions?",
      "What is the importance of insurance in financial planning?",
      "How do I assess my insurance needs?",
      "What are the common mistakes to avoid when buying insurance?",
      "How often should I review my insurance policies?",
      "What is the role of an insurance advisor?",
      "How do I compare different insurance policies effectively?"
    ];
  };
  
  const suggestedQuestions = getSuggestedQuestions();
  
  const handleQuestionClick = (question) => {
    setInputMessage(question);
    // Auto-send the question after a short delay
    setTimeout(() => {
      handleSend();
    }, 100);
  };
  
  // Function to render message text with clickable policy names
  const renderMessageWithClickablePolicies = (text, sender) => {
    const parts = [];
    let currentText = text;
    let keyCounter = 0;
    
    // Check if this is a comparison scenario (2+ policies selected)
    const isComparison = policiesToCompare.length >= 2;
    
    // First, process action links
    const actionRegex = /\[ACTION:(BROWSE_POLICIES|POLICY_FEATURES)\](.*?)\[\/ACTION\]/g;
    const segments = [];
    let lastIndex = 0;
    let match;
    
    while ((match = actionRegex.exec(text)) !== null) {
      // Add text before the action link
      if (match.index > lastIndex) {
        segments.push({ type: 'text', content: text.substring(lastIndex, match.index) });
      }
      
      // Add the action link
      segments.push({
        type: 'action',
        action: match[1],
        label: match[2],
        index: match.index
      });
      
      lastIndex = match.index + match[0].length;
    }
    
    // Add remaining text
    if (lastIndex < text.length) {
      segments.push({ type: 'text', content: text.substring(lastIndex) });
    }
    
    // If no action links found, add all as text
    if (segments.length === 0) {
      segments.push({ type: 'text', content: text });
    }
    
    // Now process each segment for policy names
    segments.forEach((segment, segIndex) => {
      if (segment.type === 'action') {
        // Render action link as a button
        const handleActionClick = () => {
          if (segment.action === 'BROWSE_POLICIES') {
            onMenuClick(); // Open the menu side panel
          } else if (segment.action === 'POLICY_FEATURES') {
            setShowChatPolicyFeaturesDropdown(true); // Open policy features dropdown
          }
        };
        
        parts.push(
          <button
            key={`action-${keyCounter++}`}
            onClick={handleActionClick}
            className={`${sender === 'user'
              ? 'text-white underline font-bold hover:bg-white/20 rounded px-1 py-0.5 transition-colors'
              : 'text-cyan-600 hover:text-cyan-800 underline font-medium cursor-pointer'
            }`}
            aria-label={segment.label}
          >
            {segment.label}
          </button>
        );
      } else {
        // Process text segment for policy names
        const policyNameRegex = /"([^"]+)"/g;
        let textLastIndex = 0;
        let policyMatch;
        
        while ((policyMatch = policyNameRegex.exec(segment.content)) !== null) {
          // Add text before the policy name
          if (policyMatch.index > textLastIndex) {
            const textBefore = segment.content.substring(textLastIndex, policyMatch.index);
            // Check if the text contains HTML tags
            if (textBefore.includes('<') && textBefore.includes('>')) {
              parts.push(
                <span
                  key={`html-${keyCounter++}`}
                  dangerouslySetInnerHTML={{ __html: textBefore }}
                />
              );
            } else {
              parts.push(textBefore);
            }
          }
          
          // Add clickable policy name (only if not in comparison mode)
          const policyName = policyMatch[1];
          if (isComparison) {
            // In comparison mode, just show the policy name as plain text with quotes
            parts.push(
              <span key={`policy-text-${keyCounter++}`} className="font-medium">
                "{policyName}"
              </span>
            );
          } else {
            // Normal mode: show clickable policy link
          parts.push(
            <button
              key={`policy-${keyCounter++}`}
              onClick={() => {
                const policy = policiesData.find(p => p.name === policyName);
                if (policy) {
                  onPolicyNameClick(policy);
                }
              }}
              className={`${sender === 'user'
                ? 'text-white underline font-bold hover:bg-white/20 rounded px-1 py-0.5 transition-colors'
                : 'text-cyan-600 hover:text-cyan-800 hover:underline font-medium'
              }`}
              aria-label={`View details for ${policyName}`}
            >
              {policyName}
            </button>
          );
          }
          
          textLastIndex = policyMatch.index + policyMatch[0].length;
        }
        
        // Add remaining text from this segment
        if (textLastIndex < segment.content.length) {
          const remainingText = segment.content.substring(textLastIndex);
          // Check if the text contains HTML tags
          if (remainingText.includes('<') && remainingText.includes('>')) {
            parts.push(
              <span
                key={`html-${keyCounter++}`}
                dangerouslySetInnerHTML={{ __html: remainingText }}
              />
            );
          } else {
            parts.push(remainingText);
          }
        }
      }
    });
    
    return parts;
  };
  
  // Handle compare button click - MODIFIED to show split screen immediately
  const handleCompareButtonClick = () => {
    setShowComparisonSidePanel(true);
  };
  
  // Handle close comparison panel
  const handleCloseComparisonPanel = () => {
    setShowComparisonSidePanel(false);
  };
  
  // Handle feature click in PolicyFeaturesPanel
  const handleFeatureClick = (feature) => {
    // Send a message to the chat about this feature (no quotes to avoid underline styling)
    const message = `Can you tell me more about ${feature} in this policy?`;
    onSendMessage(message, 'user');
    // Close the panel
    setExpandedQuestion(null);
  };
  
  // Handle back to categories in PolicyFeaturesPanel
  const handleBackToCategories = () => {
    setExpandedQuestion(null);
    setShowPolicyFeaturesDropdown(true);
  };
  
  // Check if message contains payment-related keywords
  const isPaymentRelated = (text) => {
    const textLower = text.toLowerCase();

    // Exclude co-payment related text
    if (textLower.includes('co-payment') || textLower.includes('copayment')) {
      return false;
    }

    // Exclude common insurance terminology that isn't about making payment
    const exclusions = [
      'before buying',
      'after buying',
      'buying a policy',
      'buying insurance',
      'when buying',
      'premium',
      'premiums',
      'low premium',
      'higher premium',
      'claim settlement',
      'insurer pays',
      'insurance pays',
      'you pay from',
      'pay for medical',
      'pays for',
      'coverage pays',
      'cost-sharing',
      'cost more',
      'healthcare costs',
      'medical costs',
      'treatment costs',
      'hospital costs',
      'nicu costs',
      'out-of-pocket',
      'price',
      'affordable',
      'affordability'
    ];

    if (exclusions.some(exclusion => textLower.includes(exclusion))) {
      return false;
    }

    // Only match specific payment intent phrases
    const paymentPhrases = [
      'proceed to payment',
      'make payment',
      'make a payment',
      'payment section',
      'payment page',
      'pay now',
      'subscribe now',
      'purchase now',
      'buy now',
      'how to pay',
      'where to pay',
      'payment method',
      'payment option'
    ];

    return paymentPhrases.some(phrase =>
      textLower.includes(phrase)
    );
  };
  
  // Check if any side panel is open
  const isBlockingSidePanelOpen = showMenuSidePanel || 
                               expandedQuestion || 
                               showComparisonSidePanel ||
                               showSingleComparison ||
                               showPaymentModal ||
                               showComparePaymentModal;
  
  // Handler for feature clicks in the dropdown - MODIFIED to keep panel open on desktop
  const handleChatFeatureClick = (feature) => {
    // Send a message to the chat about this feature (no quotes to avoid underline styling)
    const message = `Can you tell me more about ${feature} in this policy?`;
    onSendMessage(message, 'user');
    // Only close the panel on mobile, keep it open on desktop
    if (windowWidth < 640) {
      setShowChatPolicyFeaturesDropdown(false);
    }
  };

  const handlePolicyFeaturesToggle = () => {
    if (onMobilePolicyFeaturesClick) {
      onMobilePolicyFeaturesClick();
      return;
    }

    if (!showChatPolicyFeaturesDropdown) {
      setShowMenuSidePanel(false);
      setShowComparisonSidePanel(false);
      setShowSingleComparison(false);
      setShowChatHistorySidebar(false);
      setExpandedFeatureCategory(null);
    }
    setShowChatPolicyFeaturesDropdown(prev => !prev);
  };
  
  // Handle payment modal close
  const handlePaymentModalClose = () => {
    setShowPaymentModal(false);
  };
  
  // Handle payment success
  const handlePaymentSuccess = () => {
    setShowPaymentModal(false);
    onPaymentScreenClick();
  };
  
  // Handle compare payment modal close
  const handleComparePaymentModalClose = () => {
    setShowComparePaymentModal(false);
    // Just close the modal - user can ask questions about the selected policies naturally
    // No automatic message sent
  };
  
  // Handle compare payment option selection
  const handleComparePaymentOptionSelected = (option) => {
    setShowComparePaymentModal(false);
    
    if (option === 'free') {
      // For free option, show the split view comparison
      setShowComparisonSidePanel(true);
    } else if (option === 'subscription') {
      // For subscription option, navigate to payment screen
      onPaymentScreenClick();
    }
  };
  
  // Handle floating policy button click
  const handleFloatingPolicyButtonClick = () => {
    if (floatingPolicy) {
      // Set policies to compare to include only the floating policy
      setPoliciesToCompare([floatingPolicy]);
      // Show single comparison panel in split view
      setShowComparisonSidePanel(true);
    }
  };
  
  return (
    <div className={`flex flex-col h-full w-full flex-grow overflow-hidden bg-slate-50 rounded-xl shadow-lg border border-gray-200 relative ${(showComparisonSidePanel || showSingleComparison) ? 'sm:flex-row-reverse' : ''}`}>
      {/* Menu Side Panel */}
      <MenuSidePanel
        isOpen={showMenuSidePanel}
        onClose={() => setShowMenuSidePanel(false)}
        selectedPolicyType={selectedPolicyType}
        setSelectedPolicyType={setSelectedPolicyType}
        policiesToCompare={policiesToCompare}
        onCompareClick={onCompareClick}
        onClearComparison={onClearComparison}
        onGetAdvice={(policy) => {
          // Call the parent handler which now handles menu closing conditionally
          onGetAdvice(policy);
        }}
        onUploadDocument={onUploadDocument}
        comparisonFeedback={comparisonFeedback}
        onChatWithPolicies={(policies, customMessage) => {
          // Don't close panel here - let parent handler decide based on subscription status
          if (onChatWithPolicies) {
            onChatWithPolicies(policies, customMessage);
          }
        }}
        policyForAdvice={initialPolicyForChat}
        setShowMenuSidePanel={setShowMenuSidePanel}
        policiesData={policiesData}  // Pass policiesData
        onShowComparePaymentModal={() => {
          // Close the menu sidebar
          setShowMenuSidePanel(false);
          // Create new chat session with selected policies to show welcome message
          if (policiesToCompare.length >= 2 && onStartNewChat) {
            onStartNewChat(policiesToCompare);
          }
        }}
      />
      
      {/* Chat History Sidebar */}
      <ChatHistorySidebar
        isOpen={showChatHistorySidebar}
        onNewChat={() => {
          if (onStartNewChat) {
            onStartNewChat();
          }
        }}
        
        chatHistories={chatHistories}
        currentChatId={currentChatId}
        onSelectChat={onSelectChat}
        userSubscription={userSubscription}
        user={user}
        onProfileClick={onProfileClick}
        onOpenGeneralChat={onOpenGeneralChat}
        onDeleteChat={onDeleteChat}
        onClearAllChats={onClearAllChats}
      />
      
      {/* Policy Features Dropdown - Mobile only with enhanced styling */}
      {showChatPolicyFeaturesDropdown && windowWidth < 640 && (
        <div className="fixed top-16 left-0 right-0 bottom-0 bg-white shadow-xl z-50 sm:hidden border-b-4 border-cyan-500 flex flex-col overflow-hidden">
          <div className="flex justify-between items-center p-4 pb-2">
            <h3 className="font-bold text-lg text-cyan-700">Policy Features</h3>
            <button 
              onClick={() => setShowChatPolicyFeaturesDropdown(false)}
              className="p-1 rounded-full hover:bg-gray-200 transition-colors"
              aria-label="Close policy features"
            >
              <svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6 text-gray-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
          
          {/* Feature Dropdowns - Scrollable container */}
          <div className="space-y-3 overflow-y-auto flex-1 px-4 py-2">
            {policyFeatures.map((category) => (
              <div key={category.id} className="border border-gray-200 rounded-lg overflow-hidden">
                <button 
                  className="w-full text-left p-3 bg-cyan-500 text-white rounded-lg hover:bg-cyan-600 transition-colors duration-200 font-medium shadow-md flex items-center justify-between"
                  onClick={() => toggleFeatureDropdown(category.id)}
                >
                  <span>{category.title}</span>
                  <svg 
                    xmlns="http://www.w3.org/2000/svg" 
                    className={`h-5 w-5 transform transition-transform duration-200 ${featureDropdowns[category.id] ? 'rotate-180' : ''}`} 
                    fill="none" 
                    viewBox="0 0 24 24" 
                    stroke="currentColor"
                  >
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l7 7m0 0l-7-7m7 7H3" />
                  </svg>
                </button>
                
                {featureDropdowns[category.id] && (
                  <div className="bg-white p-3 border-t border-gray-200">
                    <p className="text-sm text-gray-600 mb-3">{category.description}</p>
                    <ul className="space-y-2">
                      {category.features.map((feature, index) => (
                        <li key={index}>
                          <button
                            onClick={() => {
                              setShowChatPolicyFeaturesDropdown(false);
                              handleFeatureClick(feature);
                            }}
                            className="w-full text-left p-2 bg-cyan-50 hover:bg-cyan-100 rounded-lg transition-colors duration-200 flex items-center justify-between group"
                          >
                            <span className="text-gray-700 group-hover:text-cyan-700 text-sm">{feature}</span>
                            <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4 text-cyan-500 opacity-0 group-hover:opacity-100" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M14 5l7 7m0 0l-7-7m7 7H3" />
                            </svg>
                          </button>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            ))}
          </div>
          
          <div className="p-4 border-t border-gray-200 text-center bg-white">
            <button 
              onClick={() => setShowChatPolicyFeaturesDropdown(false)}
              className="text-cyan-600 font-medium text-sm"
            >
              Cancel
            </button>
          </div>
        </div>
      )}
      
      {/* Full-screen Policy Features Dropdown for Desktop */}
      {showChatPolicyFeaturesDropdown && windowWidth >= 640 && (
        <PolicyFeaturesFullScreenDropdown
          isOpen={showChatPolicyFeaturesDropdown}
          onClose={() => setShowChatPolicyFeaturesDropdown(false)}
          onFeatureClick={handleChatFeatureClick}
          policyFeatures={policyFeatures}
        />
      )}
      
      {/* Policy Listing Overlay in Chat */}
      {showPolicyListingInChat && (
        <div className="absolute inset-0 bg-white z-50 p-4 overflow-y-auto">
          <div className="flex justify-between items-center mb-4 sm:mb-6">
            <h1 className="text-xl sm:text-3xl font-semibold text-gray-800">
              {selectedPolicyType} Plans
            </h1>
            <button 
              onClick={() => setShowPolicyListingInChat(false)}
              className="p-1 sm:p-2 text-gray-600 hover:bg-gray-200 rounded-full transition-colors duration-200"
              aria-label="Close policy listing"
            >
              <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5 sm:h-6 sm:w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
          
          {/* Policy Cards Grid */}
          <div className="flex flex-col gap-4 sm:gap-6">
            {policiesData
              .filter(policy => policy.type === selectedPolicyType)
              .sort((a, b) => b.rating - a.rating)
              .map((policy) => (
                <div key={policy.id} className="bg-white rounded-xl shadow-md p-3 sm:p-4 border border-gray-200 hover:shadow-lg transition-shadow duration-200">
                  <div className="flex flex-col sm:flex-row justify-between items-start">
                    <div className="flex-1 pr-0 sm:pr-6 mb-3 sm:mb-0">
                      <h2 className="text-base sm:text-lg font-semibold text-gray-800 mb-1">{policy.name}</h2>
                      <p className="text-gray-600 text-xs sm:text-sm mb-1">{policy.company}</p>
                      <p className="text-gray-600 text-xs sm:text-sm">{policy.shortDescription}</p>
                    </div>
                    <div className="flex flex-col items-end text-right min-w-[80px] sm:min-w-[90px] ml-0 sm:ml-4">
                      <div className="flex flex-col items-end">
                        <div className="text-xs sm:text-sm text-yellow-500 mb-1">
                          {'â˜…'.repeat(Math.floor(policy.rating))}
                          {policy.rating % 1 !== 0 && 'â˜…'}
                        </div>
                        <div className="text-xs text-gray-600">({policy.reviewsCount} reviews)</div>
                      </div>
                    </div>
                  </div>
                  
                  <div className="flex flex-col sm:flex-row justify-center space-y-2 sm:space-y-0 sm:space-x-3 mt-4">
                    <button
                      onClick={() => onGetAdvice(policy)}
                      className="bg-cyan-100 text-cyan-700 py-2 px-4 rounded-lg hover:bg-cyan-200 transition-colors duration-200 text-xs sm:text-sm font-medium"
                      aria-label={`Get unbiased advice for ${policy.name}`}
                    >
                      Get Unbiased Advice
                    </button>
                    <button
                      onClick={() => onCompareClick(policy)}
                      disabled={policiesToCompare.length >= 5 && !policiesToCompare.some(p => p.id === policy.id)} // Updated to 5
                      className={`py-2 px-4 rounded-lg transition-colors duration-200 text-xs sm:text-sm font-medium
                        ${policiesToCompare.some(p => p.id === policy.id)
                          ? 'bg-purple-500 text-white hover:bg-purple-600 shadow-md'
                          : policiesToCompare.length >= 5
                            ? 'bg-gray-300 text-gray-500 cursor-not-allowed'
                            : 'bg-green-100 text-green-700 hover:bg-green-200'
                        }`}
                      aria-label={`${policiesToCompare.some(p => p.id === policy.id) ? 'Selected for comparison' : `Compare ${policy.name}`}`}
                      aria-pressed={policiesToCompare.some(p => p.id === policy.id)}
                    >
                      {policiesToCompare.some(p => p.id === policy.id) ? 'Selected' : 'Compare'}
                    </button>
                  </div>
                </div>
              ))}
          </div>
        </div>
      )}
      
      {/* Split Screen View - Comparison on left, Chat on right (desktop only) */}
      {(showComparisonSidePanel || showSingleComparison) && (
        <div className="hidden sm:block sm:w-1/2">
          <PolicyComparisonSidePanel 
            policies={policiesToCompare}
            onClose={() => {
              setShowComparisonSidePanel(false);
              setShowSingleComparison(false);
            }}
            onSendMessage={onSendMessage}
            isSplitView={true}
            onFeatureClick={onFeatureClick}
          />
        </div>
      )}
      
      {/* Regular Chat Interface */}
      {/* min-h-0 is crucial for flex children to allow shrinking below content size */}
      <div className={`flex flex-col flex-1 min-h-0 overflow-hidden ${(showComparisonSidePanel || showSingleComparison) ? 'sm:w-1/2' : 'w-full'}`}>
        {/* Mobile pinned policy header - shown for single policy or comparison */}
        {isMobile && !showComparisonSidePanel && (floatingPolicy || policiesToCompare.length >= 2) && (
          <div className={`bg-gradient-to-r from-cyan-50 to-blue-50 border-b-2 border-cyan-200 shadow-sm transition-all duration-300 ${headerMinimized ? 'py-1.5 px-3' : 'p-3'}`}>
            <div className="text-center">
              {!headerMinimized && (
                <h2 className="text-sm font-semibold text-gray-700 mb-1">Hello, Policy Advisor</h2>
              )}
              
              {/* Single policy view */}
              {floatingPolicy && policiesToCompare.length < 2 && (
      <div className="flex items-center justify-center gap-2">

  <button
    onClick={handleFloatingPolicyButtonClick}
    className="text-cyan-600 font-semibold hover:underline flex items-center gap-1"
  >
    <svg xmlns="http://www.w3.org/2000/svg" className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
    </svg>

    <span>{floatingPolicy.name}</span>
  </button>

  {/* ✅ CANCEL BUTTON (VISIBLE ALWAYS) */}
  <button
    onClick={(e) => {
      e.stopPropagation();

    }}
    className="bg-red-500 text-white rounded-full w-5 h-5 flex items-center justify-center text-xs font-bold"
  >
    ✖
  </button>

</div>
              )}
              
              {/* Multiple policies comparison view */}
              {policiesToCompare.length >= 2 && (
                <div className="text-xs">
                  <div className="flex items-center justify-center gap-1">
                    <span className="text-gray-600">Comparing {policiesToCompare.length} policies:</span>
                    <button
                      onClick={handleCompareButtonClick}
                      className="text-cyan-600 font-semibold hover:underline flex items-center gap-1"
                      aria-label="View comparison table"
                    >
                      <svg xmlns="http://www.w3.org/2000/svg" className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 17V7m0 10a2 2 0 01-2 2H5a2 2 0 01-2-2V7a2 2 0 012-2h2a2 2 0 012 2m0 10a2 2 0 002 2h2a2 2 0 002-2M9 7a2 2 0 012-2h2a2 2 0 012 2m0 10V7m0 10a2 2 0 002 2h2a2 2 0 002-2V7a2 2 0 00-2-2h-2a2 2 0 00-2 2" />
                      </svg>
                      <span>View Comparison</span>
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>
        )}
        
        {/* Chat messages container with proper scrolling */}
        <div
          ref={messagesContainerRef}
          className="flex-1 overflow-y-auto px-2 py-3 sm:p-4 thin-scrollbar min-h-0"
        >
          <div className="w-full max-w-2xl mx-auto px-1 sm:px-0">
            {/* Show heading on desktop, or on mobile when no floatingPolicy */}
            {(windowWidth >= 640 || !floatingPolicy) && (
            <h1 className="text-2xl sm:text-3xl font-semibold text-gray-800 mb-4 sm:mb-6 text-center">Hello, Policy Advisor</h1>
            )}
            
            {/* Initial message with clickable policy name - always shown when viewing a policy */}
            {initialPolicyForChat && (
              <div className="flex justify-start mb-4">
                <div className="p-3 sm:p-5 rounded-2xl max-w-[92%] sm:max-w-[85%] break-words bg-gradient-to-br from-white to-gray-50 text-gray-800 shadow-md border border-gray-200">
                  <div className="gemini-response">
                    <p>
                      Hello! I'm your Policy Advisor. You're viewing{" "}
                      <button
                        className="text-cyan-600 font-medium hover:underline"
                        onClick={() => onPolicyNameClick(initialPolicyForChat)}
                      >
                        {initialPolicyForChat.name}
                      </button>
                      . What would you like to know about this policy?
                    </p>
                  </div>
                </div>
              </div>
            )}
            
            {messages.length === 0 && !initialPolicyForChat && initialBotMessageText && (
              <div className="flex justify-start mb-4">
                <div className="p-3 sm:p-5 rounded-2xl max-w-[92%] sm:max-w-[85%] break-words bg-gradient-to-br from-white to-gray-50 text-gray-800 shadow-md border border-gray-200">
                  <div className="gemini-response">
                    <p>{initialBotMessageText}</p>
                  </div>
                </div>
              </div>
            )}
            
            <div className="space-y-4 sm:space-y-5">
              <AnimatePresence mode="popLayout">
                {messages.map((message, index) => {
                // Check if this is a comparison message
                const isComparisonMessage = message.sender === 'user' && 
                  message.text.includes('I would like to discuss comparing') &&
                  message.text.includes('Can you help me understand the differences');
                
                // Check if this is a payment-related message
                const isPaymentMessage = isPaymentRelated(message.text);
                
                // Check if this is a comparison response (contains comparison HTML)
                const isComparisonResponse = message.sender === 'bot' && 
                  message.text.includes('policy-comparison-container');
                
                  // Check if bot message mentions multiple compared policies
                  const isBotComparisonMessage = message.sender === 'bot' &&
                    policiesToCompare.length >= 2 &&
                    policiesToCompare.filter(p => message.text.includes(p.name)).length >= 2;

                return (
                    <motion.div
                    key={message.id}
                      variants={messageVariants}
                      initial="hidden"
                      animate="visible"
                      exit="exit"
                      layout
                    className={`flex ${message.sender === 'user' ? 'justify-end' : 'justify-start'}`}
                  >
                      <motion.div
                        whileHover={{ scale: 1.02 }}
                        transition={{ duration: 0.2 }}
                        className={`${message.sender === 'user' ? 'px-3 py-1.5 sm:px-5 sm:py-2' : 'p-3 sm:p-5'} rounded-2xl ${isComparisonResponse ? 'max-w-[98%] sm:max-w-[95%]' : 'max-w-[92%] sm:max-w-[85%]'} break-words
                        ${message.sender === 'user'
                            ? 'bg-gradient-to-r from-cyan-500 to-blue-500 text-white shadow-lg hover:shadow-xl'
                            : 'bg-gradient-to-br from-white to-gray-50 text-gray-800 shadow-md border border-gray-200 hover:shadow-lg'
                        }`}
                    >
                      {/* Check if message contains HTML (from Gemini API) */}
                      {message.sender === 'bot' && message.text.includes('<div') ? (
                        <div
                          dangerouslySetInnerHTML={{ __html: message.text }}
                          className="gemini-response"
                        />
                      ) : (message.sender === 'bot' || message.sender === 'user') && (message.text.includes('"') || message.text.includes('[ACTION:') || message.text.includes('<p>') || message.text.includes('<strong>') || message.text.includes('<em>')) ? (
                        isComparisonMessage ? (
                          <div>
                            {renderMessageWithClickablePolicies(
                              message.text.replace(' Compare', ''), // Remove "Compare" from text
                              message.sender
                            )}
                            <motion.button
                              whileHover={{ scale: 1.05 }}
                              whileTap={{ scale: 0.95 }}
                              onClick={handleCompareButtonClick}
                              className="mt-3 bg-gradient-to-r from-purple-600 to-pink-600 text-white hover:from-purple-700 hover:to-pink-700 text-xs sm:text-sm font-medium py-2.5 px-5 rounded-lg transition-all duration-200 flex items-center gap-2 shadow-md hover:shadow-lg"
                              aria-label="View comparison table"
                            >
                              <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 17V7m0 10a2 2 0 01-2 2H5a2 2 0 01-2-2V7a2 2 0 012-2h2a2 2 0 012 2m0 10a2 2 0 002 2h2a2 2 0 002-2M9 7a2 2 0 012-2h2a2 2 0 012 2m0 10V7m0 10a2 2 0 002 2h2a2 2 0 002-2V7a2 2 0 00-2-2h-2a2 2 0 00-2 2" />
                              </svg>
                              View Comparison Table
                            </motion.button>
                          </div>
                        ) : isBotComparisonMessage ? (
                          <div>
                            <div className="gemini-response">
                              <p>{renderMessageWithClickablePolicies(message.text, message.sender)}</p>
                            </div>
                            <motion.button
                              whileHover={{ scale: 1.05 }}
                              whileTap={{ scale: 0.95 }}
                              onClick={handleCompareButtonClick}
                              className="mt-3 bg-gradient-to-r from-purple-600 to-pink-600 text-white hover:from-purple-700 hover:to-pink-700 text-xs sm:text-sm font-medium py-2.5 px-5 rounded-lg transition-all duration-200 flex items-center gap-2 shadow-md hover:shadow-lg"
                              aria-label="View comparison table"
                            >
                              <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 17V7m0 10a2 2 0 01-2 2H5a2 2 0 01-2-2V7a2 2 0 012-2h2a2 2 0 012 2m0 10a2 2 0 002 2h2a2 2 0 002-2M9 7a2 2 0 012-2h2a2 2 0 012 2m0 10V7m0 10a2 2 0 002 2h2a2 2 0 002-2V7a2 2 0 00-2-2h-2a2 2 0 00-2 2" />
                              </svg>
                              View Comparison Table
                            </motion.button>
                          </div>
                        ) : isPaymentMessage && message.sender === 'bot' ? (
                          <div>
                            {renderMessageWithClickablePolicies(message.text, message.sender)}
                            <motion.button
                              whileHover={{ scale: 1.05 }}
                              whileTap={{ scale: 0.95 }}
                              onClick={() => setShowPaymentModal(true)}
                              className="mt-3 bg-gradient-to-r from-purple-600 to-pink-600 text-white hover:from-purple-700 hover:to-pink-700 text-xs sm:text-sm font-medium py-2.5 px-5 rounded-lg transition-all duration-200 shadow-md hover:shadow-lg"
                              aria-label="Proceed to payment"
                            >
                              Proceed to Payment
                            </motion.button>
                          </div>
                        ) : (
                          renderMessageWithClickablePolicies(message.text, message.sender)
                        )
                      ) : (
                        message.text
                      )}
                      
                      {/* Render clickable suggested questions for clarification (v4) */}
                      {message.sender === 'bot' && message.isClarification && message.suggestedQuestions && message.suggestedQuestions.length > 0 && (
                        <div className="mt-4 pt-4 border-t border-gray-300">
                          <p className="text-xs text-gray-500 mb-2 font-medium">Click a question to ask:</p>
                          {message.suggestedQuestions.map((question, idx) => (
                            <motion.button
                              key={`suggestion-${idx}`}
                              initial={{ opacity: 0, x: -10 }}
                              animate={{ opacity: 1, x: 0 }}
                              transition={{ delay: idx * 0.08 }}
                              whileHover={{ scale: 1.02 }}
                              whileTap={{ scale: 0.98 }}
                              onClick={() => {
                                setInputMessage(question);
                                setTimeout(() => {
                                  onSendMessage(question, 'user');
                                  setInputMessage('');
                                }, 100);
                              }}
                              className="w-full text-left px-4 py-3 mb-2 text-sm bg-gradient-to-r from-cyan-50 to-blue-50 text-cyan-800 rounded-lg border border-cyan-300 shadow-sm hover:shadow-md hover:border-cyan-400 cursor-pointer transition-all duration-200 font-medium"
                            >
                              {question}
                            </motion.button>
                          ))}
                        </div>
                      )}

                      {/* Render follow-up questions if present (non-clarification) */}
                      {message.sender === 'bot' && !message.isClarification && message.followUpQuestions && message.followUpQuestions.length > 0 && (
                        <div className="mt-4 pt-4 border-t border-gray-300">
                          {message.followUpQuestions.map((question, idx) => {
                            // Check if question contains ACTION links
                            const hasActionLink = question.includes('[ACTION:');

                            if (hasActionLink) {
                              // Parse and render ACTION links
                              const actionRegex = /\[ACTION:(BROWSE_POLICIES|POLICY_FEATURES)\](.*?)\[\/ACTION\]/g;
                              const parts = [];
                              let lastIndex = 0;
                              let match;

                              while ((match = actionRegex.exec(question)) !== null) {
                                // Add text before ACTION
                                if (match.index > lastIndex) {
                                  parts.push(
                                    <span key={`text-${idx}-${lastIndex}`}>
                                      {question.substring(lastIndex, match.index)}
                                    </span>
                                  );
                                }

                                // Add ACTION link as clickable
                                const action = match[1];
                                const label = match[2];
                                parts.push(
                                  <button
                                    key={`action-${idx}-${match.index}`}
                                    onClick={(e) => {
                                      e.stopPropagation();
                                      if (action === 'BROWSE_POLICIES') {
                                        onMenuClick();
                                      } else if (action === 'POLICY_FEATURES') {
                                        setShowChatPolicyFeaturesDropdown(true);
                                      }
                                    }}
                                    className="text-cyan-700 hover:text-cyan-900 underline font-medium"
                                  >
                                    {label}
                                  </button>
                                );

                                lastIndex = match.index + match[0].length;
                              }

                              // Add remaining text
                              if (lastIndex < question.length) {
                                parts.push(
                                  <span key={`text-${idx}-${lastIndex}`}>
                                    {question.substring(lastIndex)}
                                  </span>
                                );
                              }

                              return (
                                <motion.div
                                  key={idx}
                                  initial={{ opacity: 0, x: -10 }}
                                  animate={{ opacity: 1, x: 0 }}
                                  transition={{ delay: idx * 0.05 }}
                                  className="w-full text-left px-4 py-3 mb-2 text-sm bg-gradient-to-r from-blue-50 to-indigo-50 text-gray-700 rounded-lg border border-blue-200 shadow-sm"
                                >
                                  {parts}
                                </motion.div>
                              );
                            } else {
                              // Regular follow-up question (non-clickable suggestion)
                              return (
                                <motion.div
                                  key={idx}
                                  initial={{ opacity: 0, x: -10 }}
                                  animate={{ opacity: 1, x: 0 }}
                                  transition={{ delay: idx * 0.05 }}
                                  className="w-full text-left px-4 py-3 mb-2 text-sm bg-gradient-to-r from-blue-50 to-indigo-50 text-gray-600 rounded-lg border border-blue-200 shadow-sm cursor-default italic"
                                >
                                  {question}
                                </motion.div>
                              );
                            }
                          })}
                        </div>
                      )}
                    </motion.div>
                  </motion.div>
                );
              })}
              </AnimatePresence>
            </div>
              <div ref={chatEndRef} />
          </div>
        </div>
        {/* Bottom section with suggested questions, input message bar, and tip */}
        {/* flex-shrink-0 prevents this section from shrinking, pb-safe adds safe area padding on iOS */}
        <div className="border-t border-gray-200 bg-white flex-shrink-0 pb-[env(safe-area-inset-bottom)]">
          {/* Suggested Questions Section - hide on mobile when keyboard is open */}
          {!(isMobile && isKeyboardOpen) && (
          <div className="px-3 sm:px-4 py-2 bg-white border-b border-gray-200">
            <p className="text-xs sm:text-sm text-gray-600 mb-1 text-center"></p>
            
            {/* Auto-scrolling questions for both mobile and desktop */}
            <AutoScrollingQuestions 
              questions={suggestedQuestions}
              onQuestionClick={handleQuestionClick}
              shouldScroll={shouldScrollQuestions}
            />
          </div>
          )}
          
          {/* Input message bar */}
          <div className="px-1.5 py-2 sm:p-4 bg-slate-50">
            <div className="w-full max-w-2xl mx-auto flex flex-col">
              <div className="flex items-center">
                {/* Tip/Info icon - web only, left of input */}
                <div className="relative hidden sm:block mr-2 flex-shrink-0">
                  <motion.button
                    whileHover={{ scale: 1.1 }}
                    whileTap={{ scale: 0.9 }}
                    onClick={() => setShowInfoTooltip(!showInfoTooltip)}
                    onMouseEnter={() => setShowInfoTooltip(true)}
                    onMouseLeave={() => setShowInfoTooltip(false)}
                    className="p-1.5 text-cyan-600 hover:bg-cyan-50 rounded-full transition-colors duration-200"
                    aria-label="Tip"
                    type="button"
                  >
                    <Lightbulb className="h-5 w-5" />
                  </motion.button>
                  <AnimatePresence>
                    {showInfoTooltip && (
                      <motion.div
                        initial={{ opacity: 0, y: 10, scale: 0.9 }}
                        animate={{ opacity: 1, y: 0, scale: 1 }}
                        exit={{ opacity: 0, y: 10, scale: 0.9 }}
                        transition={{ duration: 0.2 }}
                        onMouseEnter={() => setShowInfoTooltip(true)}
                        onMouseLeave={() => setShowInfoTooltip(false)}
                        className="absolute bottom-full left-0 mb-2 w-64 bg-cyan-600 text-white text-xs rounded-lg p-3 shadow-lg z-50"
                      >
                        <button
                          onClick={() => setShowInfoTooltip(false)}
                          className="absolute top-2 right-2 text-white hover:bg-cyan-700 rounded-full p-0.5"
                          aria-label="Close tip"
                        >
                          <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                          </svg>
                        </button>
                        <div className="font-medium mb-1">Tip:</div>
                        <div className="pr-6">Explore different policy features to find the best coverage for your needs</div>
                        <div className="absolute top-full left-4 -mt-1 w-0 h-0 border-l-4 border-r-4 border-t-4 border-l-transparent border-r-transparent border-t-cyan-600"></div>
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>

              <motion.div
                className="flex-1 flex items-center border-2 border-gray-200 rounded-xl sm:rounded-2xl bg-white shadow-md px-1.5 sm:px-3 py-1.5 sm:py-2 hover:border-cyan-300 transition-colors duration-200"
                whileFocus="focus"
                initial="blur"
              >
                <motion.button
                  whileHover={{ scale: 1.1, rotate: 90 }}
                  whileTap={{ scale: 0.9 }}
                  className="p-1 sm:p-2 text-gray-500 hover:bg-gray-100 rounded-full transition-colors duration-200 flex-shrink-0"
                  aria-label="Add attachment"
                >
                  <Plus className="h-4 w-4 sm:h-5 sm:w-5" />
                </motion.button>
                <input
                  ref={inputRef}
                  type="text"
                  placeholder="Ask Policy Advisor..."
                  value={inputMessage}
                  onChange={(e) => setInputMessage(e.target.value)}
                  onKeyPress={(e) => {
                    if (e.key === 'Enter') {
                      handleSend();
                    }
                  }}
                  onFocus={() => {
                    setIsInputFocused(true);
                    // On mobile, scroll input into view after a delay for keyboard to open
                    if (isMobile) {
                      // Multiple scroll attempts to handle keyboard animation
                      setTimeout(scrollInputIntoView, 100);
                      setTimeout(scrollInputIntoView, 300);
                      setTimeout(scrollInputIntoView, 500);
                    }
                  }}
                  onBlur={() => setIsInputFocused(false)}
                  className="flex-1 min-w-0 p-1.5 sm:p-2 rounded-xl sm:rounded-2xl focus:outline-none bg-transparent font-inter text-sm sm:text-base text-cyan-700 placeholder:text-gray-400"
                  aria-label="Ask Policy Advisor"
                />
                
                {/* Disclaimer icon - shows tooltip on tap/hover */}
                <div className="relative ml-1 sm:ml-2">
                  <motion.button
                    whileHover={{ scale: 1.1 }}
                    whileTap={{ scale: 0.9 }}
                    onClick={() => setShowTipTooltip(!showTipTooltip)}
                    onMouseEnter={() => setShowTipTooltip(true)}
                    onMouseLeave={() => setShowTipTooltip(false)}
                    className="p-1 sm:p-1.5 text-amber-500 hover:bg-amber-50 rounded-full transition-colors duration-200"
                    aria-label="Disclaimer"
                    type="button"
                  >
                    <AlertTriangle className="h-4 w-4 sm:h-5 sm:w-5" />
                  </motion.button>
                  {/* Tooltip - appears on tap/hover */}
                  <AnimatePresence>
                    {showTipTooltip && (
                      <motion.div
                        initial={{ opacity: 0, y: 10, scale: 0.9 }}
                        animate={{ opacity: 1, y: 0, scale: 1 }}
                        exit={{ opacity: 0, y: 10, scale: 0.9 }}
                        transition={{ duration: 0.2 }}
                        onMouseEnter={() => setShowTipTooltip(true)}
                        onMouseLeave={() => setShowTipTooltip(false)}
                        className="absolute bottom-full right-0 mb-2 w-72 bg-amber-600 text-white text-xs rounded-lg p-3 shadow-lg z-50"
                      >
                  <button
                          onClick={() => setShowTipTooltip(false)}
                          className="absolute top-2 right-2 text-white hover:bg-amber-700 rounded-full p-0.5"
                          aria-label="Close disclaimer"
                  >
                          <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                    </svg>
                  </button>
                        <div className="font-medium mb-1">Disclaimer:</div>
                        <div className="pr-6">This AI guide is for informational purposes only and should be used for cross-referencing insurance documents. It does not constitute professional advice.</div>
                        {/* Arrow pointing down */}
                        <div className="absolute top-full right-4 -mt-1 w-0 h-0 border-l-4 border-r-4 border-t-4 border-l-transparent border-r-transparent border-t-amber-600"></div>
                      </motion.div>
                )}
                  </AnimatePresence>
              </div>
              
                <motion.button
                  variants={sendButtonVariants}
                  initial="idle"
                  whileHover="hover"
                  whileTap="tap"
                  onClick={handleSend}
                  disabled={!inputMessage.trim()}
                  className={`flex-shrink-0 p-1.5 sm:p-2 rounded-full shadow-md transition-all duration-200 ml-1 sm:ml-2 min-w-[34px] min-h-[34px] sm:min-w-[40px] sm:min-h-[40px] flex items-center justify-center ${
                    inputMessage.trim()
                      ? 'bg-gradient-to-r from-cyan-600 to-cyan-700 text-white hover:shadow-lg'
                      : 'bg-gray-200 text-gray-400 cursor-not-allowed'
                  }`}
                  aria-label="Send message"
                >
                  <Send className="h-4 w-4 sm:h-5 sm:w-5" />
                </motion.button>
              </motion.div>
              </div>

              {/* Choose policy button + Info icon for mobile only - hide when keyboard is open */}
              {!isKeyboardOpen && (
                <div className="flex items-center justify-center gap-3 mt-2 sm:hidden pb-safe">
                  <motion.button
                    whileHover={{ scale: 1.05 }}
                    whileTap={{ scale: 0.95 }}
                    onClick={onMenuClick}
                    className="bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-700 hover:to-blue-700 text-white font-medium py-2 px-4 rounded-lg flex items-center justify-center transition-all duration-200 shadow-md text-sm touch-manipulation"
                    aria-label="Choose Policy"
                  >
                    <Grid3x3 className="h-4 w-4 mr-1.5" />
                    <span>Choose Policy</span>
                  </motion.button>
                  <motion.button
                    whileHover={{ scale: 1.05 }}
                    whileTap={{ scale: 0.95 }}
                    onClick={handlePolicyFeaturesToggle}
                    className="bg-white border border-cyan-200 text-cyan-700 font-medium py-2 px-4 rounded-lg flex items-center justify-center transition-all duration-200 shadow-sm text-sm touch-manipulation"
                    aria-label="Policy Features"
                  >
                    <span>Policy Features</span>
                  </motion.button>
                  {/* Tip/Info icon - mobile only, right of Choose Policy */}
                  <div className="relative flex-shrink-0">
                    <motion.button
                      whileHover={{ scale: 1.1 }}
                      whileTap={{ scale: 0.9 }}
                      onClick={() => setShowInfoTooltip(!showInfoTooltip)}
                      className="p-1.5 text-cyan-600 hover:bg-cyan-50 rounded-full transition-colors duration-200"
                      aria-label="Tip"
                      type="button"
                    >
                      <Lightbulb className="h-4 w-4" />
                    </motion.button>
                    <AnimatePresence>
                      {showInfoTooltip && (
                        <motion.div
                          initial={{ opacity: 0, y: 10, scale: 0.9 }}
                          animate={{ opacity: 1, y: 0, scale: 1 }}
                          exit={{ opacity: 0, y: 10, scale: 0.9 }}
                          transition={{ duration: 0.2 }}
                          className="absolute bottom-full right-0 mb-2 w-64 bg-cyan-600 text-white text-xs rounded-lg p-3 shadow-lg z-50"
                        >
                          <button
                            onClick={() => setShowInfoTooltip(false)}
                            className="absolute top-2 right-2 text-white hover:bg-cyan-700 rounded-full p-0.5"
                            aria-label="Close tip"
                          >
                            <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                            </svg>
                          </button>
                          <div className="font-medium mb-1">Tip:</div>
                          <div className="pr-6">Explore different policy features to find the best coverage for your needs</div>
                          <div className="absolute top-full right-4 -mt-1 w-0 h-0 border-l-4 border-r-4 border-t-4 border-l-transparent border-r-transparent border-t-cyan-600"></div>
                        </motion.div>
                      )}
                    </AnimatePresence>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
      
      {/* Floating Policy Button - Only shown on desktop when comparison panels are closed */}
      {floatingPolicy && windowWidth >= 640 && !showComparisonSidePanel && !showSingleComparison && (
        <button
          onClick={handleFloatingPolicyButtonClick}
          className="hidden sm:flex fixed top-20 z-20 items-center h-9 bg-gradient-to-r from-cyan-600 to-blue-600 backdrop-blur-md text-white px-4 rounded-full shadow-md border border-cyan-400/40 transition-all duration-300 hover:from-cyan-500 hover:to-blue-500 hover:shadow-xl hover:scale-105 hover:border-cyan-300/60 text-sm"
          style={{ left: floatingButtonLeft }}
          aria-label={`View ${floatingPolicy.name} details`}
        >
          <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4 mr-1.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
          <span className="font-semibold">{floatingPolicy.name}</span>
        </button>
      )}

      {/* Floating Comparison Button - Only shown on desktop in comparison mode when panels are closed */}
     
     {!floatingPolicy && policiesToCompare?.length >= 1 && windowWidth >= 640 && !showComparisonSidePanel && !showSingleComparison && (
  <div
    className="hidden sm:flex fixed top-20 z-20"
    style={{ left: floatingButtonLeft }}
  >
    <button
      onClick={() => setShowComparisonSidePanel(true)}
      className="relative flex items-center h-10 bg-gradient-to-r from-purple-600 to-indigo-600 backdrop-blur-md text-white px-5 pr-8 rounded-full shadow-md border border-purple-400/40 transition-all duration-300 hover:from-purple-500 hover:to-indigo-500 hover:shadow-xl hover:scale-105 hover:border-purple-300/60 text-sm"
      aria-label="View policy comparison"
    >
      {/* ICON */}
      <Grid3x3 className="h-4 w-4 mr-2" />

      {/* TEXT + TOOLTIP */}
      <div className="relative group flex items-center">
        <span className="font-semibold text-sm">
          {policiesToCompare.map(p => p.name.split(' ')[0]).join(' vs ')}
        </span>

        {/* TOOLTIP */}
        <div className="absolute left-0 top-full mt-2 opacity-0 group-hover:opacity-100 transition-opacity duration-150 bg-white text-gray-800 text-xs px-3 py-2 rounded-lg shadow-lg border border-gray-200 z-50 min-w-max">
          <div className="font-semibold text-gray-600 mb-1">Comparing:</div>
          {policiesToCompare.map((p, index) => (
            <div key={index} className="flex items-start gap-1">
              <span className="text-cyan-600">â€¢</span>
              <span>{p.name}</span>
            </div>
          ))}
        </div>
      </div>

      {/* ðŸ”¥ HIGHLIGHTED CANCEL ICON */}
      <span
        onClick={(e) => {
          e.stopPropagation(); // prevent opening panel
          onClearComparison(); // clear policies â†’ button disappears
        }}
        title="Clear comparison"
        className="absolute -top-2 -right-2 bg-white text-purple-700 rounded-full w-6 h-6 flex items-center justify-center shadow-lg border-2 border-purple-500 hover:bg-purple-600 hover:text-white cursor-pointer text-sm font-bold transition-all duration-200 hover:scale-110"
      >
        ✖
      </span>
    </button>
  </div>
)}
      
      {/* Payment Modal */}
      {showPaymentModal && (
        <div className="fixed inset-0 flex items-center justify-center z-50 bg-black bg-opacity-50">
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-md mx-4 relative">
            {/* Close button */}
            <button 
              onClick={handlePaymentModalClose}
              className="absolute top-4 right-4 text-gray-500 hover:text-gray-700 z-10"
            >
              <svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
            
            <div className="p-6">
              <h2 className="text-2xl font-bold text-center mb-6">Ready to get started?</h2>
              <p className="text-center text-gray-600 mb-8">Organize your inbox with the click of a button</p>
              
              <div className="space-y-4 mb-8">
                {/* Starter Plan */}
                <div className="border border-gray-200 rounded-lg p-4 hover:border-cyan-300 transition-colors">
                  <div className="flex justify-between items-center mb-2">
                    <h3 className="font-bold text-lg">Starter Plan</h3>
                    <span className="text-cyan-600 font-bold">Free</span>
                  </div>
                  <ul className="space-y-2 text-sm text-gray-600">
                    <li className="flex items-center">
                      <svg className="w-4 h-4 text-green-500 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                      </svg>
                      Delete up to 2000 emails
                    </li>
                    <li className="flex items-center">
                      <svg className="w-4 h-4 text-green-500 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                      </svg>
                      Basic AI categorization
                    </li>
                  </ul>
                  <button className="w-full mt-4 py-2 bg-gray-100 text-gray-800 rounded-lg hover:bg-gray-200 transition-colors">
                    Current Plan
                  </button>
                </div>
                
                {/* One Time Fee Plan */}
                <div className="border-2 border-cyan-500 rounded-lg p-4 relative">
                  <div className="absolute -top-3 left-1/2 transform -translate-x-1/2 bg-cyan-500 text-white text-xs px-3 py-1 rounded-full">
                    POPULAR
                  </div>
                  <div className="flex justify-between items-center mb-2">
                    <h3 className="font-bold text-lg">One Time Fee Plan</h3>
                    <span className="text-cyan-600 font-bold">199</span>
                  </div>
                  <ul className="space-y-2 text-sm text-gray-600">
                    <li className="flex items-center">
                      <svg className="w-4 h-4 text-green-500 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                      </svg>
                      Unlimited deletions
                    </li>
                    <li className="flex items-center">
                      <svg className="w-4 h-4 text-green-500 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                      </svg>
                      Advanced AI filtering
                    </li>
                    <li className="flex items-center">
                      <svg className="w-4 h-4 text-green-500 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                      </svg>
                      Priority support
                    </li>
                  </ul>
                  <button 
                    onClick={handlePaymentSuccess}
                    className="w-full mt-4 py-2 bg-cyan-600 text-white rounded-lg hover:bg-cyan-700 transition-colors"
                  >
                    Upgrade Now
                  </button>
                </div>
                
                {/* Subscription Plan */}
                <div className="border border-gray-200 rounded-lg p-4 hover:border-cyan-300 transition-colors">
                  <div className="flex justify-between items-center mb-2">
                    <h3 className="font-bold text-lg">Subscription Plan</h3>
                    <span className="text-cyan-600 font-bold">299/year</span>
                  </div>
                  <ul className="space-y-2 text-sm text-gray-600">
                    <li className="flex items-center">
                      <svg className="w-4 h-4 text-green-500 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                      </svg>
                      Unlimited deletions
                    </li>
                    <li className="flex items-center">
                      <svg className="w-4 h-4 text-green-500 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                      </svg>
                      Advanced AI filtering
                    </li>
                    <li className="flex items-center">
                      <svg className="w-4 h-4 text-green-500 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                      </svg>
                      Priority support
                    </li>
                    <li className="flex items-center">
                      <svg className="w-4 h-4 text-green-500 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                      </svg>
                      Monthly updates
                    </li>
                  </ul>
                  <button className="w-full mt-4 py-2 bg-cyan-600 text-white rounded-lg hover:bg-cyan-700 transition-colors">
                    Subscribe
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
      {/* Compare Payment Modal */}
      {showComparePaymentModal && (
        <PaymentModalForCompare
          onCancel={handleComparePaymentModalClose}
          onOptionSelected={handleComparePaymentOptionSelected}
        />
      )}
      {/* Check My Policy Free Button - Only shown when blocking side panels are not open */}
      {!isBlockingSidePanelOpen && (
        <div className="absolute right-4 top-4 z-10 flex items-center gap-2">
          {/* Desktop version - original functionality */}
          <button
            onClick={onMenuClick}
            className="hidden sm:flex h-9 px-4 bg-gradient-to-r from-cyan-600 to-blue-600 text-white rounded-full hover:from-cyan-700 hover:to-blue-700 transition-colors duration-200 text-sm font-semibold shadow-md items-center"
            aria-label="Check My Policy Free"
          >
            <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4 mr-1.5 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            Choose Policy
          </button>
        </div>
      )}
      
      {/* Mobile Policy Comparison Overlay */}
      {showComparisonSidePanel && (
        <div className="sm:hidden">
          <PolicyComparisonSidePanel
            policies={policiesToCompare}
            onClose={handleCloseComparisonPanel}
            onSendMessage={onSendMessage}
            isSplitView={false}
            onFeatureClick={(feature) => {
              onFeatureClick(feature);
              handleCloseComparisonPanel();
            }}
          />
        </div>
      )}
      
      {/* Policy Features Panel */}
      {expandedQuestion && (
        <PolicyFeaturesPanel 
          featureCategory={expandedQuestion} 
          onClose={() => {
            setExpandedQuestion(null);
            setExpandedFeatureCategory(null);
          }} 
          onBackToCategories={handleBackToCategories}
          onFeatureClick={handleFeatureClick}
          categoryName={selectedFeatureCategoryName}
          selectedPolicyType={selectedPolicyType}  // Pass selectedPolicyType
          policiesData={policiesData}  // Pass policiesData
        />
      )}
    </div>
  );
};
// Main App component that orchestrates all screens and navigation

export default PolicyAdvisorChat;
