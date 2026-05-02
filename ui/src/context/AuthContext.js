import React, { createContext, useContext, useState, useEffect } from 'react';

const AuthContext = createContext(null);

const API_BASE_URL = process.env.REACT_APP_API_URL || '';

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const initializeAuth = async () => {
      const storedUser = localStorage.getItem('user');
      if (storedUser) {
        try {
          const parsedUser = JSON.parse(storedUser);
          const userId = parsedUser?.user?.id || parsedUser?.id;

          if (userId) {
            // Fetch fresh profile data from database
            try {
              const response = await fetch(`${API_BASE_URL}/api/user/profile/${userId}`);
              if (response.ok) {
                const data = await response.json();
                if (data.status === 'success' && data.user) {
                  // Update with fresh data from database
                  const freshUserData = {
                    user: data.user,
                    token: parsedUser?.token || 'mock-jwt-token'
                  };
                  setUser(freshUserData);
                  localStorage.setItem('user', JSON.stringify(freshUserData));
                } else {
                  // API returned success but no user, use stored data
                  setUser(parsedUser);
                }
              } else if (response.status === 404) {
                // User not found in database, clear localStorage
                console.warn('User not found in database, clearing local session');
                localStorage.removeItem('user');
              } else {
                // Other error, fall back to stored data
                setUser(parsedUser);
              }
            } catch (fetchError) {
              console.warn('Failed to fetch profile from server, using cached data:', fetchError);
              setUser(parsedUser);
            }
          } else {
            // No user ID, use stored data as-is
            setUser(parsedUser);
          }
        } catch (error) {
          console.error('Error parsing stored user:', error);
          localStorage.removeItem('user');
        }
      }
      setLoading(false);
    };

    initializeAuth();
  }, []);

  const login = (userData) => {
    setUser(userData);
    localStorage.setItem('user', JSON.stringify(userData));
  };

  const logout = () => {
    setUser(null);
    localStorage.removeItem('user');
  };

  const updateUser = (updates) => {
    const updated = { ...user, ...updates };
    setUser(updated);
    localStorage.setItem('user', JSON.stringify(updated));
  };

  const value = {
    user,
    loading,
    login,
    logout,
    updateUser,
    isAuthenticated: !!user,
    // Check both possible structures: user.user.is_premium (from backend) or user.subscription.active (legacy)
    isSubscribed: user?.user?.is_premium || user?.is_premium || user?.subscription?.active || false,
    questionCount: user?.user?.questions_count || user?.questionCount || 0,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};
