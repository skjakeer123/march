import React from 'react';
import Button from "../common/Button";
import Modal from "../common/Modal";

// Payment Modal for Compare Button
const PaymentModalForCompare = ({ onCancel, onOptionSelected }) => (
  <Modal isOpen={true} onClose={onCancel} size="md" contentClassName="p-8">
    <div className="text-center mb-6">
      <h2 className="text-2xl font-bold text-gray-800 mb-2">Ready to get started?</h2>
      <p className="text-gray-600">Organize your inbox with the click of a button</p>
    </div>

    <div className="space-y-4 mb-8">
      <div className="border-2 border-cyan-500 rounded-lg p-4 bg-cyan-50 transition-colors">
        <div className="flex justify-between items-center mb-2">
          <h3 className="font-bold text-lg text-cyan-700">Starter Plan</h3>
          <span className="px-2 py-1 text-xs font-semibold text-white bg-cyan-600 rounded-full">Current Plan</span>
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
        <Button
          onClick={() => onOptionSelected('free')}
          className="w-full mt-4 py-2 bg-cyan-600 text-white rounded-lg shadow hover:bg-cyan-700"
        >
          Current Plan
        </Button>
      </div>

      <div className="border border-gray-200 rounded-lg p-4 bg-gray-100 opacity-70">
        <div className="flex justify-between items-center mb-2 text-gray-500">
          <h3 className="font-bold text-lg">Subscription Plan</h3>
          <span className="font-semibold">299/year</span>
        </div>
        <ul className="space-y-2 text-sm text-gray-500">
          <li className="flex items-center">
            <svg className="w-4 h-4 text-gray-400 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
            </svg>
            Unlimited deletions
          </li>
          <li className="flex items-center">
            <svg className="w-4 h-4 text-gray-400 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
            </svg>
            Advanced AI filtering
          </li>
          <li className="flex items-center">
            <svg className="w-4 h-4 text-gray-400 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
            </svg>
            Priority support
          </li>
          <li className="flex items-center">
            <svg className="w-4 h-4 text-gray-400 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
            </svg>
            Monthly updates
          </li>
        </ul>
        <Button
          onClick={() => onOptionSelected('subscription')}
          className="w-full mt-4 py-2 bg-gray-300 text-gray-600 rounded-lg"
          disabled
        >
          Subscribe
        </Button>
      </div>
    </div>
  </Modal>
);

export default PaymentModalForCompare;
