/**
 * Gemini API service for policy document analysis
 */

import { CHAT_API_URL, CHAT_V4_API_URL, GEMINI_API_URL } from '../utils/config';
import { apiRequestJSON, withJsonBody } from './apiClient';

class GeminiApiService {
  /**
   * Unified chat API with intent-based routing
   * @param {string} question - User's question
   * @param {Array} policyIds - Array of policy IDs (optional)
   * @param {Array} chatHistory - Previous chat messages
   * @returns {Promise<Object>} - Chat response with intent and answer
   */
  static async chatWithAI(question, policyIds = [], chatHistory = []) {
    try {
      const data = await apiRequestJSON(
        CHAT_API_URL,
        withJsonBody({
          question,
          policy_ids: policyIds,
          chat_history: chatHistory,
        }),
        { retries: 2 }
      );

      // Log prompt info for debugging custom prompts
      if (data.prompt_info) {
        console.log('[PROMPT INFO]', {
          router: data.prompt_info.router_prompt,
          handler: data.prompt_info.handler_prompt,
          preview: data.prompt_info.prompt_preview,
          node: data.node_executed,
          intent: data.intent
        });
      }

      return {
        response: data.response,
        intent: data.intent,
        classification: data.classification,
        followUpQuestions: data.follow_up_questions || [],
        comparisonType: data.comparison_type,
        individualAnswers: data.individual_answers,
        data: data.data,
        policyName: data.policy_name,
        providerName: data.provider_name,
        promptInfo: data.prompt_info
      };
    } catch (error) {
      console.error('Error calling Chat API:', error);
      throw error;
    }
  }
  /**
   * V4 Chat API with clarification support
   * @param {string} question - User's question
   * @param {Array} policyIds - Array of policy IDs (optional)
   * @param {Array} chatHistory - Previous chat messages
   * @returns {Promise<Object>} - Chat response with clarification metadata
   */
  static async chatWithAI_v4(question, policyIds = [], chatHistory = []) {
    try {
      const data = await apiRequestJSON(
        CHAT_V4_API_URL,
        withJsonBody({
          question,
          policy_ids: policyIds,
          chat_history: chatHistory,
        }),
        { retries: 2 }
      );

      if (data.prompt_info) {
        console.log('[PROMPT INFO V4]', {
          router: data.prompt_info.router_prompt,
          handler: data.prompt_info.handler_prompt,
          node: data.node_executed,
          intent: data.intent,
          clarification: data.clarification,
        });
      }

      return {
        response: data.response,
        intent: data.intent,
        classification: data.classification,
        followUpQuestions: data.follow_up_questions || [],
        comparisonType: data.comparison_type,
        individualAnswers: data.individual_answers,
        data: data.data,
        policyName: data.policy_name,
        providerName: data.provider_name,
        promptInfo: data.prompt_info,
        // V4 clarification fields
        isClarification: data.is_clarification || false,
        suggestedQuestions: data.suggested_questions || [],
        clarification: data.clarification || null,
      };
    } catch (error) {
      console.error('Error calling Chat V4 API:', error);
      throw error;
    }
  }

  /**
   * Send a question about a specific policy to Gemini 2.5 Pro
   * @param {Object} policy - The selected policy object
   * @param {string} question - User's question
   * @param {Array} chatHistory - Previous chat messages
   * @returns {Promise<string>} - Gemini's response
   */
  static async askPolicyQuestion(policy, question, chatHistory = []) {
    try {
      const data = await apiRequestJSON(
        GEMINI_API_URL,
        withJsonBody({
          policy_id: policy.id,
          policy_name: policy.name,
          policy_company: policy.company,
          product_uin: policy.product_uin,
          question,
          chat_history: chatHistory,
          model: 'gemini-2.5-pro',
        }),
        { retries: 1 }
      );
      return {
        response: data.response,
        followUpQuestions: data.follow_up_questions || []
      };
    } catch (error) {
      console.error('Error calling Gemini API:', error);
      throw error;
    }
  }

  /**
   * Get policy document analysis
   * @param {Object} policy - The selected policy object
   * @returns {Promise<Object>} - Policy analysis
   */
  static async getPolicyAnalysis(policy) {
    try {
      return apiRequestJSON(
        `${GEMINI_API_URL}/analyze`,
        withJsonBody({
          policy_id: policy.id,
          policy_name: policy.name,
          product_uin: policy.product_uin,
        }),
        { retries: 1 }
      );
    } catch (error) {
      console.error('Error getting policy analysis:', error);
      throw error;
    }
  }
}

export default GeminiApiService;

