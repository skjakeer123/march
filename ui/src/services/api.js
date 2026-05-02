/**
 * API service for fetching insurance policy data from the backend
 */

import { API_BASE_URL } from '../utils/config';
import { apiRequestJSON } from './apiClient';

class ApiService {
  static async fetchPolicies(filters = {}) {
    try {
      const queryParams = new URLSearchParams();
      
      // Add filters to query parameters
      Object.entries(filters).forEach(([key, value]) => {
        if (value !== null && value !== undefined && value !== '') {
          queryParams.append(key, value);
        }
      });
      
      const url = `${API_BASE_URL}/policies${queryParams.toString() ? `?${queryParams.toString()}` : ''}`;
      return apiRequestJSON(url, {}, { retries: 2 });
    } catch (error) {
      console.error('Error fetching policies:', error);
      throw error;
    }
  }

  static async fetchPolicyById(policyId) {
    try {
      return apiRequestJSON(`${API_BASE_URL}/policies/${policyId}`);
    } catch (error) {
      console.error('Error fetching policy:', error);
      throw error;
    }
  }

  static async fetchStatistics() {
    try {
      return apiRequestJSON(`${API_BASE_URL}/statistics`, {}, { retries: 1 });
    } catch (error) {
      console.error('Error fetching statistics:', error);
      throw error;
    }
  }

  static async fetchProviders() {
    try {
      return apiRequestJSON(`${API_BASE_URL}/providers`, {}, { retries: 1 });
    } catch (error) {
      console.error('Error fetching providers:', error);
      throw error;
    }
  }

  static async fetchCategories() {
    try {
      return apiRequestJSON(`${API_BASE_URL}/categories`, {}, { retries: 1 });
    } catch (error) {
      console.error('Error fetching categories:', error);
      throw error;
    }
  }

  static async searchPolicies(searchFilters) {
    return this.fetchPolicies(searchFilters);
  }
}

export default ApiService;

