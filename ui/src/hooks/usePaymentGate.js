import { useCallback } from 'react';
import { useAuth } from '../context/AuthContext';

const FREE_QUESTION_LIMIT = 10;

export const usePaymentGate = () => {
  const { isAuthenticated, isSubscribed, questionCount, updateUser } = useAuth();

  // Check if user can perform action
  const canPerformAction = useCallback((action) => {
    if (!isAuthenticated) {
      return { allowed: false, reason: 'login', message: 'Please login to continue' };
    }

    // Subscribed users can do anything
    if (isSubscribed) {
      return { allowed: true };
    }

    // Free users have limitations
    switch (action) {
      case 'ask_question':
        if (questionCount >= FREE_QUESTION_LIMIT) {
          return { 
            allowed: false, 
            reason: 'questions_exceeded', 
            message: `You've reached your free question limit of ${FREE_QUESTION_LIMIT}. Upgrade to continue!` 
          };
        }
        return { allowed: true };

      case 'get_advice':
      case 'compare_policies':
        return { 
          allowed: false, 
          reason: 'feature_locked', 
          message: 'This feature is available for subscribed users only. Upgrade to unlock!' 
        };

      default:
        return { allowed: true };
    }
  }, [isAuthenticated, isSubscribed, questionCount]);

  // Increment question count
  const incrementQuestionCount = useCallback(async () => {
    if (!isAuthenticated) return;

    const newCount = questionCount + 1;
    updateUser({ questionCount: newCount });

    // TODO: Also update on backend
    try {
      await fetch(`/api/users/${useAuth().user?.phone}/increment-questions`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
      });
    } catch (error) {
      console.error('Failed to update question count on server:', error);
    }
  }, [isAuthenticated, questionCount, updateUser]);

  // Check and handle action with automatic blocking
  const gatedAction = useCallback((action, callback, onBlocked) => {
    const result = canPerformAction(action);

    if (result.allowed) {
      // If specific actions need tracking
      if (action === 'ask_question') {
        incrementQuestionCount();
      }
      callback();
    } else {
      onBlocked?.(result.reason, result.message);
    }

    return result.allowed;
  }, [canPerformAction, incrementQuestionCount]);

  return {
    canPerformAction,
    gatedAction,
    incrementQuestionCount,
    freeQuestionsRemaining: Math.max(0, FREE_QUESTION_LIMIT - questionCount),
    isAtLimit: questionCount >= FREE_QUESTION_LIMIT && !isSubscribed,
  };
};
