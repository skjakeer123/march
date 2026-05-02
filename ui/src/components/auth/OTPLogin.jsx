import React, { useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import Button from '../common/Button';
import ProfileForm from '../common/ProfileForm';
import { apiRequestJSON, withJsonBody } from '../../services/apiClient';

const OTPLogin = ({ onClose, onLoginSuccess }) => {
  const [phone, setPhone] = useState('');
  const [otp, setOTP] = useState(['', '', '', '', '', '']);
  const [step, setStep] = useState('phone'); // 'phone', 'otp', or 'profile'
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [verifiedUser, setVerifiedUser] = useState(null);
  const { login } = useAuth();

  const handlePhoneSubmit = async (e) => {
    e.preventDefault();
    setError('');

    // Validate phone number
    if (!/^[6-9]\d{9}$/.test(phone)) {
      setError('Please enter a valid 10-digit mobile number');
      return;
    }

    setLoading(true);

    try {
      const response = await apiRequestJSON('/api/auth/otp/send', withJsonBody({ phone }));
      if (response.status === 'success') {
        setStep('otp');
        alert("OTP sent! (Use 246802 for testing)");
      }
    } catch (err) {
      console.error('Error sending OTP:', err);
      setError('Failed to send OTP. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleOTPChange = (index, value) => {
    if (!/^\d*$/.test(value)) return;

    const newOTP = [...otp];
    newOTP[index] = value;
    setOTP(newOTP);

    // Auto-focus next input
    if (value && index < 5) {
      document.getElementById(`otp-${index + 1}`)?.focus();
    }
  };

  const handleOTPSubmit = async (e) => {
    e.preventDefault();
    setError('');

    const otpValue = otp.join('');
    if (otpValue.length !== 6) {
      setError('Please enter complete OTP');
      return;
    }

    setLoading(true);

    try {
      const response = await apiRequestJSON('/api/auth/otp/verify', withJsonBody({ phone, otp: otpValue }));
      if (response.status === 'success') {
        const userData = response.user;
        // Save auth immediately so token is available for profile API call
        login({ user: userData, token: 'mock-jwt-token' });

        // Check if profile is complete
        if (!userData.name || !userData.gender || !userData.age) {
          setVerifiedUser(userData);
          setStep('profile');
        } else {
          onLoginSuccess?.();
          onClose();
        }
      } else {
        setError(response.message || 'Invalid OTP');
      }
    } catch (err) {
      console.error('Error verifying OTP:', err);
      setError('Invalid OTP or verification failed.');
    } finally {
      setLoading(false);
    }
  };

  const handleProfileComplete = (updatedUser) => {
    login({ user: updatedUser, token: 'mock-jwt-token' });
    onLoginSuccess?.();
    onClose();
  };

  const handleResendOTP = async () => {
    setLoading(true);
    setError('');

    try {
      const response = await apiRequestJSON('/api/auth/otp/send', withJsonBody({ phone }));
      if (response.status === 'success') {
        alert("OTP resent! (Use 246802 for testing)");
      }
    } catch (err) {
      console.error('Error resending OTP:', err);
      setError('Failed to resend OTP');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-2xl shadow-2xl w-full max-w-md p-6 sm:p-8 relative">
        {/* Close Button */}
        <button
          onClick={onClose}
          className="absolute top-4 right-4 text-gray-400 hover:text-gray-600 transition-colors"
          aria-label="Close"
        >
          <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>

        {step === 'profile' && verifiedUser ? (
          <div className="pt-2">
            <ProfileForm userId={verifiedUser.id} onComplete={handleProfileComplete} />
          </div>
        ) : (
          <>
            {/* Header */}
            <div className="text-center mb-6">
              <h2 className="text-2xl font-bold text-gray-800 mb-2">Welcome Back!</h2>
              <p className="text-gray-600">
                {step === 'phone'
                  ? 'Enter your mobile number to continue'
                  : `Enter the OTP sent to ${phone}`}
              </p>
            </div>

            {error && (
              <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg text-red-600 text-sm">
                {error}
              </div>
            )}

            {step === 'phone' ? (
              <form onSubmit={handlePhoneSubmit}>
                <div className="mb-6">
                  <label htmlFor="phone" className="block text-sm font-medium text-gray-700 mb-2">
                    Mobile Number
                  </label>
                  <div className="flex items-center border-2 border-gray-300 rounded-lg px-3 py-2 focus-within:border-cyan-500 transition-colors">
                    <span className="text-gray-500 mr-2">+91</span>
                    <input
                      id="phone"
                      type="tel"
                      value={phone}
                      onChange={(e) => setPhone(e.target.value.replace(/\D/g, '').slice(0, 10))}
                      placeholder="Enter 10-digit number"
                      className="flex-1 outline-none text-gray-800"
                      autoFocus
                    />
                  </div>
                </div>

                <Button
                  type="submit"
                  disabled={loading || phone.length !== 10}
                  className="w-full bg-gradient-to-r from-cyan-600 to-blue-600 text-white py-3 rounded-lg font-semibold hover:shadow-lg transition-all duration-300 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {loading ? 'Sending OTP...' : 'Send OTP'}
                </Button>
              </form>
            ) : (
              <form onSubmit={handleOTPSubmit}>
                <div className="mb-6">
                  <label className="block text-sm font-medium text-gray-700 mb-3">
                    Enter 6-Digit OTP
                  </label>
                  <div className="flex justify-between gap-2">
                    {otp.map((digit, index) => (
                      <input
                        key={index}
                        id={`otp-${index}`}
                        type="text"
                        value={digit}
                        onChange={(e) => handleOTPChange(index, e.target.value)}
                        maxLength={1}
                        className="w-12 h-12 text-center text-xl font-semibold border-2 border-gray-300 rounded-lg focus:border-cyan-500 focus:outline-none transition-colors"
                        autoFocus={index === 0}
                      />
                    ))}
                  </div>
                </div>

                <Button
                  type="submit"
                  disabled={loading || otp.join('').length !== 6}
                  className="w-full bg-gradient-to-r from-cyan-600 to-blue-600 text-white py-3 rounded-lg font-semibold hover:shadow-lg transition-all duration-300 disabled:opacity-50 disabled:cursor-not-allowed mb-3"
                >
                  {loading ? 'Verifying...' : 'Verify OTP'}
                </Button>

                <div className="text-center">
                  <button
                    type="button"
                    onClick={handleResendOTP}
                    disabled={loading}
                    className="text-cyan-600 hover:text-cyan-700 font-medium text-sm disabled:opacity-50"
                  >
                    Resend OTP
                  </button>
                  <span className="mx-2 text-gray-400">|</span>
                  <button
                    type="button"
                    onClick={() => {
                      setStep('phone');
                      setOTP(['', '', '', '', '', '']);
                      setError('');
                    }}
                    className="text-gray-600 hover:text-gray-700 font-medium text-sm"
                  >
                    Change Number
                  </button>
                </div>
              </form>
            )}
          </>
        )}
      </div>
    </div>
  );
};

export default OTPLogin;
