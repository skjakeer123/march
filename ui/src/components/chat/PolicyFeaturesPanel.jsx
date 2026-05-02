import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { ArrowLeft, X, ChevronRight, Lightbulb, Sparkles } from 'lucide-react';
import { POLICY_FEATURES as policyFeatures } from '../../utils/constants';

const PolicyFeaturesPanel = ({
  featureCategory,
  onClose,
  onBackToCategories,
  onFeatureClick,
  categoryName,
}) => {
  if (!featureCategory) {
    return null;
  }

  const selectedFeature = policyFeatures.find((feature) => feature.id === featureCategory);

  if (!selectedFeature) {
    return null;
  }

  // Animation variants
  const panelVariants = {
    hidden: { x: '100%', opacity: 0 },
    visible: {
      x: 0,
      opacity: 1,
      transition: {
        type: 'spring',
        stiffness: 300,
        damping: 30,
        staggerChildren: 0.1
      }
    },
    exit: {
      x: '100%',
      opacity: 0,
      transition: { duration: 0.2 }
    }
  };

  const itemVariants = {
    hidden: { opacity: 0, x: 20 },
    visible: {
      opacity: 1,
      x: 0,
      transition: { duration: 0.3 }
    }
  };

  return (
    <motion.div
      variants={panelVariants}
      initial="hidden"
      animate="visible"
      exit="exit"
      className="fixed inset-y-0 right-0 w-full sm:w-1/3 bg-gradient-to-br from-white via-blue-50/30 to-indigo-50/30 shadow-2xl z-50 flex flex-col rounded-l-2xl border-l-2 border-blue-200"
    >
      <motion.div
        initial={{ y: -20, opacity: 0 }}
        animate={{ y: 0, opacity: 1 }}
        transition={{ delay: 0.1 }}
        className="p-5 border-b-2 border-blue-200 bg-gradient-to-r from-blue-600 to-indigo-600 flex justify-between items-center rounded-tl-2xl"
      >
        <div className="flex items-center">
          <motion.button
            whileHover={{ scale: 1.1, x: -5 }}
            whileTap={{ scale: 0.9 }}
            onClick={onBackToCategories}
            className="flex items-center text-white hover:text-blue-100 mr-3 bg-white/20 hover:bg-white/30 px-3 py-2 rounded-lg transition-all"
          >
            <ArrowLeft className="h-5 w-5" />
            <span className="ml-1 text-sm font-medium">Back</span>
          </motion.button>
          <motion.div
            initial={{ scale: 0 }}
            animate={{ scale: 1 }}
            transition={{ delay: 0.2, type: 'spring' }}
          >
            <Sparkles className="h-5 w-5 text-yellow-300 mr-2" />
          </motion.div>
          <h3 className="text-lg font-bold text-white">{categoryName || selectedFeature.title}</h3>
        </div>
        <motion.button
          whileHover={{ scale: 1.1, rotate: 90 }}
          whileTap={{ scale: 0.9 }}
          onClick={onClose}
          className="p-2 text-white hover:bg-white/20 rounded-full transition-colors duration-200"
          aria-label="Close policy features"
        >
          <X className="h-6 w-6" />
        </motion.button>
      </motion.div>

      <div className="flex-grow overflow-y-auto p-6">
        <motion.div variants={itemVariants}>
          <motion.h2
            initial={{ scale: 0.9 }}
            animate={{ scale: 1 }}
            className="text-2xl font-bold bg-gradient-to-r from-blue-600 to-indigo-600 bg-clip-text text-transparent mb-3"
          >
            {selectedFeature.title}
          </motion.h2>
          <motion.p
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.2 }}
            className="text-gray-600 text-base mb-6 leading-relaxed"
          >
            {selectedFeature.description}
          </motion.p>
        </motion.div>

        <motion.div variants={itemVariants} className="mb-6">
          <h3 className="text-lg font-bold text-gray-800 mb-4 flex items-center">
            <motion.div
              animate={{ rotate: [0, 10, -10, 0] }}
              transition={{ duration: 2, repeat: Infinity, repeatDelay: 3 }}
            >
              <Sparkles className="h-5 w-5 text-blue-600 mr-2" />
            </motion.div>
            Key Features
          </h3>
          <ul className="space-y-3">
            {selectedFeature.features.map((feature, index) => (
              <motion.li
                key={index}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: index * 0.05 }}
              >
                <motion.button
                  whileHover={{ scale: 1.02, x: 5 }}
                  whileTap={{ scale: 0.98 }}
                  onClick={() => {
                    onFeatureClick(feature);
                    onClose();
                  }}
                  className="w-full text-left p-4 bg-gradient-to-r from-blue-50 to-indigo-50 hover:from-blue-100 hover:to-indigo-100 rounded-xl transition-all duration-200 flex items-center justify-between group shadow-sm hover:shadow-md border border-blue-200"
                >
                  <span className="text-gray-700 group-hover:text-blue-700 font-medium">{feature}</span>
                  <ChevronRight className="h-5 w-5 text-blue-500 opacity-0 group-hover:opacity-100 transition-opacity" />
                </motion.button>
              </motion.li>
            ))}
          </ul>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4 }}
          className="mt-6 p-5 bg-gradient-to-br from-amber-50 to-yellow-50 rounded-xl border-2 border-amber-200 shadow-md"
        >
          <div className="flex items-start">
            <motion.div
              animate={{ scale: [1, 1.2, 1] }}
              transition={{ duration: 2, repeat: Infinity }}
            >
              <Lightbulb className="h-6 w-6 text-amber-500 mr-3 flex-shrink-0 mt-0.5" />
            </motion.div>
            <div>
              <p className="text-sm text-amber-800 font-bold mb-2">Pro Tip</p>
              <p className="text-sm text-gray-700 leading-relaxed">
                Click on any feature to learn more about it in the chat. Our advisor will provide detailed information tailored to your needs.
              </p>
            </div>
          </div>
        </motion.div>
      </div>
    </motion.div>
  );
};

export default PolicyFeaturesPanel;

