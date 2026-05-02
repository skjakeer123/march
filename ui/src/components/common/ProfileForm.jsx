import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { User, ArrowRight } from 'lucide-react';
import { apiRequestJSON, withJsonBody } from '../../services/apiClient';

const ProfileForm = ({ userId, onComplete }) => {
  const [name, setName] = useState('');
  const [gender, setGender] = useState('');
  const [age, setAge] = useState('');
  const [email, setEmail] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (!name.trim()) {
      setError('Please enter your name');
      return;
    }
    if (!gender) {
      setError('Please select your gender');
      return;
    }
    const ageNum = parseInt(age, 10);
    if (!age || isNaN(ageNum) || ageNum < 1 || ageNum > 120) {
      setError('Please enter a valid age (1-120)');
      return;
    }

    setLoading(true);
    try {
      const payload = {
        user_id: String(userId),
        name: name.trim(),
        email: email.trim(),
        gender,
        age: ageNum,
      };
      const response = await apiRequestJSON('/api/user/profile', withJsonBody(payload));

      if (response.status === 'success') {
        onComplete(response.user);
      } else {
        const detail = response.detail;
        if (Array.isArray(detail)) {
          setError(detail.map(d => d.msg).join(', '));
        } else {
          setError(detail || 'Failed to save profile. Please try again.');
        }
      }
    } catch (err) {
      console.error('Profile save error:', err);
      if (err.body && err.body.detail) {
        const detail = err.body.detail;
        if (Array.isArray(detail)) {
          const messages = detail.map(d => d.msg || JSON.stringify(d)).join(', ');
          console.error('Validation errors:', detail);
          setError(messages);
        } else {
          setError(String(detail));
        }
      } else {
        setError('Failed to save profile. Please try again.');
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <motion.div
        initial={{ scale: 0 }}
        animate={{ scale: 1 }}
        transition={{ type: 'spring', duration: 0.5 }}
        className="text-center mb-6"
      >
        <div className="mx-auto bg-gradient-to-br from-cyan-500 to-blue-600 w-20 h-20 rounded-2xl flex items-center justify-center mb-4 shadow-xl">
          <User className="h-10 w-10 text-white" />
        </div>
        <h2 className="text-3xl font-bold bg-gradient-to-r from-cyan-600 to-blue-600 bg-clip-text text-transparent mb-2">
          Complete Your Profile
        </h2>
        <p className="text-gray-600">Tell us a bit about yourself</p>
      </motion.div>

      {error && (
        <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg text-red-600 text-sm">
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-5">
        {/* Name */}
        <div>
          <label htmlFor="profile-name" className="block text-sm font-semibold text-gray-700 mb-2">
            Your Name
          </label>
          <input
            type="text"
            id="profile-name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="backdrop-blur-lg bg-white/60 border border-white/40 text-gray-900 text-base rounded-xl focus:ring-2 focus:ring-cyan-500 focus:border-cyan-500 block w-full px-4 py-3 placeholder-gray-500 shadow-sm transition-all"
            placeholder="Enter your full name"
            autoFocus
          />
        </div>

        {/* Gender */}
        <div>
          <label className="block text-sm font-semibold text-gray-700 mb-2">
            Gender
          </label>
          <div className="flex gap-2">
            {['Male', 'Female', 'Other'].map((option) => (
              <button
                key={option}
                type="button"
                onClick={() => setGender(option)}
                className={`flex-1 py-3 px-4 rounded-xl font-semibold text-sm transition-all border ${
                  gender === option
                    ? 'bg-gradient-to-r from-cyan-600 to-blue-600 text-white border-transparent shadow-lg'
                    : 'backdrop-blur-lg bg-white/60 border-white/40 text-gray-700 hover:bg-white/80'
                }`}
              >
                {option}
              </button>
            ))}
          </div>
        </div>

        {/* Age */}
        <div>
          <label htmlFor="profile-age" className="block text-sm font-semibold text-gray-700 mb-2">
            Age
          </label>
          <input
            type="number"
            id="profile-age"
            value={age}
            onChange={(e) => setAge(e.target.value)}
            className="backdrop-blur-lg bg-white/60 border border-white/40 text-gray-900 text-base rounded-xl focus:ring-2 focus:ring-cyan-500 focus:border-cyan-500 block w-full px-4 py-3 placeholder-gray-500 shadow-sm transition-all"
            placeholder="Enter your age"
            min="1"
            max="120"
          />
        </div>

        {/* Email (Optional) */}
        <div>
          <label htmlFor="profile-email" className="block text-sm font-semibold text-gray-700 mb-2">
            Email <span className="text-gray-400 font-normal">(optional)</span>
          </label>
          <input
            type="email"
            id="profile-email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="backdrop-blur-lg bg-white/60 border border-white/40 text-gray-900 text-base rounded-xl focus:ring-2 focus:ring-cyan-500 focus:border-cyan-500 block w-full px-4 py-3 placeholder-gray-500 shadow-sm transition-all"
            placeholder="Enter your email"
          />
        </div>

        <motion.button
          type="submit"
          whileHover={{ scale: 1.02, y: -2 }}
          whileTap={{ scale: 0.98 }}
          disabled={loading}
          className={`w-full bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-700 hover:to-blue-700 text-white font-bold py-4 px-6 rounded-xl shadow-lg hover:shadow-xl transition-all flex items-center justify-center gap-2 ${loading ? 'opacity-70 cursor-not-allowed' : ''}`}
        >
          {loading ? 'Saving...' : 'Continue'}
          {!loading && <ArrowRight className="w-5 h-5" />}
        </motion.button>
      </form>
    </div>
  );
};

export default ProfileForm;
