import React from 'react';
import { motion } from 'framer-motion';

export const SkeletonCard = () => (
  <motion.div
    initial={{ opacity: 0 }}
    animate={{ opacity: 1 }}
    className="bg-white rounded-2xl shadow-soft p-4 sm:p-5 border-2 border-gray-200"
  >
    <div className="flex flex-col sm:flex-row justify-between items-start gap-4">
      <div className="flex-1 space-y-3 w-full">
        <div className="flex items-start gap-3">
          <div className="skeleton w-12 h-12 rounded-xl flex-shrink-0" />
          <div className="flex-1 space-y-2">
            <div className="skeleton h-5 w-3/4 rounded" />
            <div className="skeleton h-4 w-1/2 rounded" />
          </div>
        </div>
        <div className="skeleton h-4 w-full rounded" />
        <div className="skeleton h-4 w-5/6 rounded" />
      </div>
      <div className="skeleton h-6 w-20 rounded" />
    </div>
    <div className="flex gap-3 mt-5">
      <div className="skeleton h-10 flex-1 rounded-lg" />
      <div className="skeleton h-10 flex-1 rounded-lg" />
    </div>
  </motion.div>
);

export const SkeletonText = ({ width = 'full' }) => (
  <div className={`skeleton h-4 w-${width} rounded`} />
);

export const SkeletonPolicyComparison = () => (
  <div className="space-y-4">
    {[1, 2, 3].map((i) => (
      <div key={i} className="skeleton h-24 w-full rounded-xl" />
    ))}
  </div>
);

export default SkeletonCard;
