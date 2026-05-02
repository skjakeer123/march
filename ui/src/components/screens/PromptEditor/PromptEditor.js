import React, { useState, useEffect, useRef, useCallback } from 'react';
import { API_BASE_URL } from '../../../utils/config';
import { apiRequestJSON, withJsonBody } from '../../../services/apiClient';

const PromptEditor = ({ onBack, user }) => {
  const [prompts, setPrompts] = useState({});
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState({});
  const [error, setError] = useState(null);
  const [successMessage, setSuccessMessage] = useState(null);
  const [expandedPrompt, setExpandedPrompt] = useState(null);
  const [editedPrompts, setEditedPrompts] = useState({});
  const [workflowOpen, setWorkflowOpen] = useState(false);

  // Version history state
  const [historyOpen, setHistoryOpen] = useState({});
  const [histories, setHistories] = useState({});
  const [loadingHistory, setLoadingHistory] = useState({});

  // Live prompt log state
  const [logsOpen, setLogsOpen] = useState(false);
  const [logs, setLogs] = useState([]);
  const [loadingLogs, setLoadingLogs] = useState(false);
  const [autoRefresh, setAutoRefresh] = useState(false);
  const [logFilter, setLogFilter] = useState('');
  const [expandedLog, setExpandedLog] = useState(null);
  const autoRefreshRef = useRef(null);

  // Fetch prompts on mount
  useEffect(() => {
    fetchPrompts();
  }, []);

  const fetchLogs = useCallback(async (filterName) => {
    try {
      setLoadingLogs(true);
      const params = new URLSearchParams();
      const filter = filterName !== undefined ? filterName : logFilter;
      if (filter) params.set('prompt_name', filter);
      params.set('limit', '20');
      const response = await apiRequestJSON(
        `${API_BASE_URL}/prompts/logs?${params.toString()}`
      );
      setLogs(response.logs || []);
    } catch (err) {
      console.error('Error fetching prompt logs:', err);
    } finally {
      setLoadingLogs(false);
    }
  }, [logFilter]);

  // Auto-refresh polling
  useEffect(() => {
    if (autoRefresh && logsOpen) {
      autoRefreshRef.current = setInterval(() => fetchLogs(), 5000);
    }
    return () => {
      if (autoRefreshRef.current) {
        clearInterval(autoRefreshRef.current);
        autoRefreshRef.current = null;
      }
    };
  }, [autoRefresh, logsOpen, fetchLogs]);

  const fetchPrompts = async () => {
    try {
      setLoading(true);
      setError(null);
      const response = await apiRequestJSON(`${API_BASE_URL}/prompts`);
      setPrompts(response.prompts || {});
      // Initialize edited prompts with current values
      const edited = {};
      Object.keys(response.prompts || {}).forEach(key => {
        edited[key] = response.prompts[key].current;
      });
      setEditedPrompts(edited);
    } catch (err) {
      console.error('Error fetching prompts:', err);
      setError('Failed to load prompts. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const fetchHistory = async (promptName) => {
    try {
      setLoadingHistory(prev => ({ ...prev, [promptName]: true }));
      const response = await apiRequestJSON(`${API_BASE_URL}/prompts/${promptName}/history`);
      setHistories(prev => ({
        ...prev,
        [promptName]: response.history || []
      }));
    } catch (err) {
      console.error('Error fetching history:', err);
      setError(`Failed to load history for ${promptName}.`);
    } finally {
      setLoadingHistory(prev => ({ ...prev, [promptName]: false }));
    }
  };

  const toggleHistory = async (promptName) => {
    const isOpening = !historyOpen[promptName];
    setHistoryOpen(prev => ({
      ...prev,
      [promptName]: isOpening
    }));

    // Fetch history when opening
    if (isOpening && !histories[promptName]) {
      await fetchHistory(promptName);
    }
  };

  const toggleLogs = async () => {
    const opening = !logsOpen;
    setLogsOpen(opening);
    if (opening) {
      await fetchLogs();
    } else {
      setAutoRefresh(false);
    }
  };

  const handleRestoreVersion = async (promptName, version) => {
    if (!window.confirm(`Restore ${prompts[promptName]?.metadata?.name || promptName} to version ${version}?`)) {
      return;
    }

    try {
      setSaving(prev => ({ ...prev, [promptName]: true }));
      setError(null);

      await apiRequestJSON(
        `${API_BASE_URL}/prompts/${promptName}/restore/${version}`,
        { method: 'POST', headers: { 'Content-Type': 'application/json' } }
      );

      setSuccessMessage(`Restored to version ${version} successfully!`);
      setTimeout(() => setSuccessMessage(null), 3000);

      // Refresh prompts and history
      await fetchPrompts();
      await fetchHistory(promptName);
    } catch (err) {
      console.error('Error restoring version:', err);
      setError(`Failed to restore version ${version}. Please try again.`);
    } finally {
      setSaving(prev => ({ ...prev, [promptName]: false }));
    }
  };

  const handleSavePrompt = async (promptName) => {
    try {
      setSaving(prev => ({ ...prev, [promptName]: true }));
      setError(null);

      await apiRequestJSON(
        `${API_BASE_URL}/prompts/${promptName}`,
        withJsonBody({ prompt_text: editedPrompts[promptName] }, { method: 'PUT' })
      );

      setSuccessMessage(`${prompts[promptName]?.metadata?.name || promptName} saved successfully!`);
      setTimeout(() => setSuccessMessage(null), 3000);

      // Refresh prompts and history
      await fetchPrompts();
      if (historyOpen[promptName]) {
        await fetchHistory(promptName);
      }
    } catch (err) {
      console.error('Error saving prompt:', err);
      setError(`Failed to save ${promptName}. Please try again.`);
    } finally {
      setSaving(prev => ({ ...prev, [promptName]: false }));
    }
  };

  const handleResetPrompt = async (promptName) => {
    try {
      setSaving(prev => ({ ...prev, [promptName]: true }));
      setError(null);

      await apiRequestJSON(
        `${API_BASE_URL}/prompts/${promptName}/reset`,
        { method: 'POST', headers: { 'Content-Type': 'application/json' } }
      );

      setSuccessMessage(`${prompts[promptName]?.metadata?.name || promptName} reset to default!`);
      setTimeout(() => setSuccessMessage(null), 3000);

      // Refresh prompts and history
      await fetchPrompts();
      if (historyOpen[promptName]) {
        await fetchHistory(promptName);
      }
    } catch (err) {
      console.error('Error resetting prompt:', err);
      setError(`Failed to reset ${promptName}. Please try again.`);
    } finally {
      setSaving(prev => ({ ...prev, [promptName]: false }));
    }
  };

  const handleResetAll = async () => {
    if (!window.confirm('Are you sure you want to reset ALL prompts to their defaults?')) {
      return;
    }

    try {
      setLoading(true);
      setError(null);

      await apiRequestJSON(
        `${API_BASE_URL}/prompts/reset-all`,
        { method: 'POST', headers: { 'Content-Type': 'application/json' } }
      );

      setSuccessMessage('All prompts reset to defaults!');
      setTimeout(() => setSuccessMessage(null), 3000);

      // Refresh prompts and clear histories
      await fetchPrompts();
      setHistories({});
    } catch (err) {
      console.error('Error resetting all prompts:', err);
      setError('Failed to reset prompts. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const toggleExpand = (promptName) => {
    setExpandedPrompt(expandedPrompt === promptName ? null : promptName);
  };

  const handleTextChange = (promptName, value) => {
    setEditedPrompts(prev => ({
      ...prev,
      [promptName]: value
    }));
  };

  const hasChanges = (promptName) => {
    return editedPrompts[promptName] !== prompts[promptName]?.current;
  };

  const formatDate = (dateString) => {
    const date = new Date(dateString);
    return date.toLocaleString('en-IN', {
      day: '2-digit',
      month: 'short',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const formatLogTime = (isoString) => {
    const date = new Date(isoString);
    return date.toLocaleTimeString('en-IN', {
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit'
    });
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading prompts...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white shadow-sm border-b sticky top-0 z-10">
        <div className="max-w-6xl mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <button
              onClick={onBack}
              className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
            >
              <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
              </svg>
            </button>
            <div>
              <h1 className="text-xl font-bold text-gray-900">Prompt Editor</h1>
              <p className="text-sm text-gray-500">Premium Testing Feature</p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <button
              onClick={toggleLogs}
              className={`px-4 py-2 text-sm font-medium rounded-lg transition-colors flex items-center gap-2 ${
                logsOpen
                  ? 'bg-purple-100 text-purple-700 hover:bg-purple-200'
                  : 'text-purple-600 hover:bg-purple-50'
              }`}
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
              </svg>
              Live Prompt Log
            </button>
            <button
              onClick={() => setWorkflowOpen(!workflowOpen)}
              className={`px-4 py-2 text-sm font-medium rounded-lg transition-colors flex items-center gap-2 ${
                workflowOpen
                  ? 'bg-emerald-100 text-emerald-700 hover:bg-emerald-200'
                  : 'text-emerald-600 hover:bg-emerald-50'
              }`}
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 10h16M4 14h16M4 18h16" />
              </svg>
              Workflow
            </button>
            <button
              onClick={handleResetAll}
              className="px-4 py-2 text-sm font-medium text-red-600 hover:bg-red-50 rounded-lg transition-colors"
            >
              Reset All to Default
            </button>
          </div>
        </div>
      </div>

      {/* Live Prompt Log Panel */}
      {logsOpen && (
        <div className="max-w-6xl mx-auto px-4 mt-4">
          <div className="bg-purple-50 border border-purple-200 rounded-xl overflow-hidden">
            {/* Log panel header */}
            <div className="px-5 py-3 border-b border-purple-200 flex items-center justify-between">
              <div className="flex items-center gap-3">
                <h3 className="font-semibold text-purple-900 text-sm">Live Prompt Log</h3>
                <span className="text-xs text-purple-600">{logs.length} entries</span>
              </div>
              <div className="flex items-center gap-3">
                {/* Filter dropdown */}
                <select
                  value={logFilter}
                  onChange={(e) => {
                    setLogFilter(e.target.value);
                    fetchLogs(e.target.value);
                  }}
                  className="text-xs border border-purple-300 rounded px-2 py-1 bg-white text-purple-800 focus:ring-1 focus:ring-purple-400"
                >
                  <option value="">All Prompts</option>
                  {Object.keys(prompts).map(name => (
                    <option key={name} value={name}>{prompts[name]?.metadata?.name || name}</option>
                  ))}
                </select>
                {/* Auto-refresh toggle */}
                <label className="flex items-center gap-1.5 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={autoRefresh}
                    onChange={(e) => setAutoRefresh(e.target.checked)}
                    className="rounded border-purple-300 text-purple-600 focus:ring-purple-500"
                  />
                  <span className="text-xs text-purple-700">Auto-refresh (5s)</span>
                </label>
                {/* Manual refresh button */}
                <button
                  onClick={() => fetchLogs()}
                  disabled={loadingLogs}
                  className="text-xs text-purple-600 hover:text-purple-800 disabled:opacity-50"
                >
                  {loadingLogs ? 'Loading...' : 'Refresh'}
                </button>
              </div>
            </div>
            {/* Log entries */}
            <div className="max-h-96 overflow-y-auto">
              {loadingLogs && logs.length === 0 ? (
                <div className="px-5 py-8 text-center text-sm text-purple-500">
                  <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-purple-400 mx-auto mb-2"></div>
                  Loading logs...
                </div>
              ) : logs.length === 0 ? (
                <div className="px-5 py-8 text-center text-sm text-purple-500">
                  No prompt logs yet. Ask a question in the chat to generate log entries.
                </div>
              ) : (
                <div className="divide-y divide-purple-100">
                  {logs.map((log, idx) => (
                    <div key={`${log.timestamp}-${idx}`} className="px-5 py-3">
                      {/* Log entry header */}
                      <div
                        className="flex items-center justify-between cursor-pointer"
                        onClick={() => setExpandedLog(expandedLog === idx ? null : idx)}
                      >
                        <div className="flex items-center gap-2 flex-wrap">
                          <span className="text-xs font-mono text-purple-500">
                            {formatLogTime(log.timestamp)}
                          </span>
                          <span className="text-xs font-semibold text-purple-900">
                            {log.prompt_name}
                          </span>
                          <span className="text-xs text-purple-600">
                            {log.model}
                          </span>
                          <span className={`px-1.5 py-0.5 text-xs rounded font-medium ${
                            log.is_custom
                              ? 'bg-blue-100 text-blue-700'
                              : 'bg-gray-100 text-gray-600'
                          }`}>
                            {log.is_custom ? 'CUSTOM' : 'DEFAULT'}
                          </span>
                          <span className="text-xs text-purple-400">
                            {log.length.toLocaleString()} chars
                          </span>
                        </div>
                        <svg
                          className={`w-4 h-4 text-purple-400 transform transition-transform ${
                            expandedLog === idx ? 'rotate-180' : ''
                          }`}
                          fill="none"
                          stroke="currentColor"
                          viewBox="0 0 24 24"
                        >
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                        </svg>
                      </div>
                      {/* Expanded prompt text */}
                      {expandedLog === idx && (
                        <div className="mt-2">
                          <pre className="text-xs font-mono bg-white border border-purple-200 rounded-lg p-3 max-h-64 overflow-auto whitespace-pre-wrap text-gray-800">
                            {log.prompt_text}
                          </pre>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Workflow Diagram */}
      {workflowOpen && (
        <div className="max-w-6xl mx-auto px-4 mt-4">
          <div className="bg-emerald-50 border border-emerald-200 rounded-xl overflow-hidden">
            <div className="px-5 py-3 border-b border-emerald-200">
              <h3 className="font-semibold text-emerald-900 text-sm">Chat Workflow Diagram (v3 - Active)</h3>
              <p className="text-xs text-emerald-600 mt-1">How user questions flow through prompts and LLM calls (POST /api/chat/v2)</p>
            </div>
            <div className="p-5 overflow-x-auto">
              <div className="min-w-[800px]">
                {/* Entry */}
                <div className="flex justify-center mb-3">
                  <div className="bg-gray-800 text-white px-4 py-2 rounded-lg text-xs font-semibold">
                    User Question (POST /api/chat/v2)
                  </div>
                </div>
                <div className="flex justify-center mb-1">
                  <div className="w-px h-4 bg-gray-400"></div>
                </div>
                <div className="flex justify-center mb-3">
                  <div className="bg-gray-100 border border-gray-300 px-3 py-1 rounded text-[10px] text-gray-600 italic">
                    2+ policies selected? Force COMPARISON route
                  </div>
                </div>
                <div className="flex justify-center mb-3">
                  <div className="w-px h-4 bg-gray-400"></div>
                </div>

                {/* LangGraph Router */}
                <div className="flex justify-center mb-3" id="router-node">
                  <div className="bg-amber-100 border-2 border-amber-400 px-5 py-2.5 rounded-lg text-xs">
                    <span className="font-bold text-amber-800">LangGraph Router</span>
                    <span className="text-amber-600 ml-2">ROUTER_SYSTEM_PROMPT</span>
                    <span className="text-gray-500 ml-1">(gemini-2.0-flash)</span>
                  </div>
                </div>

                {/* Branch arrows - 3 branches */}
                <div className="flex justify-center mb-2">
                  <div className="relative w-[700px] h-8">
                    <div className="absolute left-1/2 top-0 w-px h-3 bg-gray-400 -translate-x-1/2"></div>
                    <div className="absolute left-[15%] top-3 right-[15%] h-px bg-gray-400"></div>
                    <div className="absolute left-[15%] top-3 w-px h-5 bg-gray-400"></div>
                    <div className="absolute left-1/2 top-3 w-px h-5 bg-gray-400 -translate-x-1/2"></div>
                    <div className="absolute right-[15%] top-3 w-px h-5 bg-gray-400"></div>
                  </div>
                </div>

                {/* Three branches */}
                <div className="grid grid-cols-3 gap-4 mb-3">
                  {/* GENERAL_CONCEPT */}
                  <div className="flex flex-col items-center gap-2">
                    <div className="bg-blue-100 border border-blue-300 px-3 py-1.5 rounded text-xs text-center w-full">
                      <div className="font-bold text-blue-800">GENERAL_CONCEPT</div>
                    </div>
                    <div className="w-px h-3 bg-gray-400"></div>
                    <div className="bg-blue-50 border border-blue-200 px-2 py-2 rounded text-xs text-center w-full">
                      <div className="font-semibold text-blue-700">General QA</div>
                      <div className="text-blue-500 mt-1 text-[10px]">GENERAL_QA_PROMPT</div>
                      <div className="text-gray-400 text-[10px]">gemini-2.5-pro</div>
                    </div>
                  </div>

                  {/* SPECIFIC_FACT */}
                  <div className="flex flex-col items-center gap-2">
                    <div className="bg-green-100 border border-green-300 px-3 py-1.5 rounded text-xs text-center w-full">
                      <div className="font-bold text-green-800">SPECIFIC_FACT</div>
                    </div>
                    <div className="w-px h-3 bg-gray-400"></div>
                    <div className="bg-orange-50 border border-orange-200 px-2 py-2 rounded text-xs text-center w-full">
                      <div className="font-semibold text-orange-700">Sub-Router</div>
                      <div className="text-orange-500 mt-1 text-[10px]">SPECIFIC_FACT_ROUTER_PROMPT</div>
                      <div className="text-gray-400 text-[10px]">gemini-2.0-flash</div>
                    </div>
                    <div className="flex justify-center w-full">
                      <div className="relative w-full h-6">
                        <div className="absolute left-1/2 top-0 w-px h-2 bg-gray-400 -translate-x-1/2"></div>
                        <div className="absolute left-[15%] top-2 right-[15%] h-px bg-gray-400"></div>
                        <div className="absolute left-[15%] top-2 w-px h-4 bg-gray-400"></div>
                        <div className="absolute right-[15%] top-2 w-px h-4 bg-gray-400"></div>
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-1.5 w-full">
                      <div className="flex flex-col gap-1.5">
                        <div className="bg-violet-50 border border-violet-200 px-1.5 py-2 rounded text-[10px] text-center">
                          <div className="font-semibold text-violet-700">DATABASE_QUERY</div>
                        </div>
                        <div className="bg-violet-50 border border-violet-200 px-1.5 py-1.5 rounded text-[10px] text-center">
                          <div className="font-semibold text-violet-700">SQL Generator</div>
                          <div className="text-violet-500 mt-0.5">SQL_GENERATION_PROMPT</div>
                          <div className="text-gray-400">2.5-pro</div>
                        </div>
                        <div className="bg-violet-50 border border-violet-200 px-1.5 py-1.5 rounded text-[10px] text-center">
                          <div className="font-semibold text-violet-700">Insights</div>
                          <div className="text-violet-500 mt-0.5">DB_QUERY_INSIGHTS_PROMPT</div>
                          <div className="text-gray-400">2.0-flash</div>
                        </div>
                      </div>
                      <div className="flex flex-col gap-1.5">
                        <div className="bg-green-50 border border-green-200 px-1.5 py-2 rounded text-[10px] text-center">
                          <div className="font-semibold text-green-700">POLICY_ANALYSIS</div>
                        </div>
                        <div className="bg-green-50 border border-green-200 px-1.5 py-1.5 rounded text-[10px] text-center">
                          <div className="font-semibold text-green-700">Simple: Policy QA</div>
                          <div className="text-green-500 mt-0.5">POLICY_QA_PROMPT</div>
                          <div className="text-gray-400">2.5-pro</div>
                        </div>
                        <div className="bg-green-50 border border-green-200 px-1.5 py-1.5 rounded text-[10px] text-center">
                          <div className="font-semibold text-green-700">Complex: PDF</div>
                          <div className="text-green-500 mt-0.5">PDF_ANALYSIS_PROMPT</div>
                          <div className="text-gray-400">2.5-pro</div>
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* COMPARISON */}
                  <div className="flex flex-col items-center gap-2">
                    <div className="bg-rose-100 border border-rose-300 px-3 py-1.5 rounded text-xs text-center w-full">
                      <div className="font-bold text-rose-800">COMPARISON</div>
                      <div className="text-rose-500 text-[9px]">forced when 2+ policies</div>
                    </div>
                    <div className="w-px h-3 bg-gray-400"></div>
                    {/* Smart Question Generator */}
                    <div className="bg-indigo-50 border-2 border-indigo-400 px-2 py-2 rounded text-xs text-center w-full">
                      <div className="font-semibold text-indigo-800">Smart Question Generator</div>
                      <div className="text-indigo-600 mt-1 text-[10px]">SMART_QUESTION_PROMPT</div>
                      <div className="text-gray-400 text-[10px]">gemini-2.0-flash</div>
                    </div>
                    {/* Mode branch arrows */}
                    <div className="flex justify-center w-full">
                      <div className="relative w-full h-6">
                        <div className="absolute left-1/2 top-0 w-px h-2 bg-gray-400 -translate-x-1/2"></div>
                        <div className="absolute left-[20%] top-2 right-[20%] h-px bg-gray-400"></div>
                        <div className="absolute left-[20%] top-2 w-px h-4 bg-gray-400"></div>
                        <div className="absolute right-[20%] top-2 w-px h-4 bg-gray-400"></div>
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-1.5 w-full">
                      {/* SINGLE_POLICY mode */}
                      <div className="flex flex-col gap-1.5">
                        <div className="bg-amber-50 border border-amber-300 px-1.5 py-1.5 rounded text-[10px] text-center">
                          <div className="font-semibold text-amber-700">SINGLE_POLICY</div>
                          <div className="text-amber-500 mt-0.5">1 PDF only</div>
                        </div>
                        <div className="bg-rose-50 border border-rose-200 px-1.5 py-1.5 rounded text-[10px] text-center">
                          <div className="font-semibold text-rose-700">PDF Analysis</div>
                          <div className="text-rose-500 mt-0.5">PDF_INDIVIDUAL_PROMPT</div>
                          <div className="text-gray-400">2.5-pro</div>
                        </div>
                        <div className="bg-rose-50 border border-rose-200 px-1.5 py-1.5 rounded text-[10px] text-center">
                          <div className="font-semibold text-rose-700">Format Response</div>
                          <div className="text-rose-500 mt-0.5">SINGLE_POLICY_RESPONSE</div>
                          <div className="text-gray-400">2.5-pro</div>
                        </div>
                      </div>
                      {/* BOTH mode */}
                      <div className="flex flex-col gap-1.5">
                        <div className="bg-teal-50 border border-teal-300 px-1.5 py-1.5 rounded text-[10px] text-center">
                          <div className="font-semibold text-teal-700">BOTH</div>
                          <div className="text-teal-500 mt-0.5">2 PDFs parallel</div>
                        </div>
                        <div className="bg-rose-50 border border-rose-200 px-1.5 py-1.5 rounded text-[10px] text-center">
                          <div className="font-semibold text-rose-700">Parallel PDF Analysis</div>
                          <div className="text-rose-500 mt-0.5">PDF_INDIVIDUAL_PROMPT x2</div>
                          <div className="text-gray-400">2.5-pro</div>
                        </div>
                        <div className="bg-rose-50 border border-rose-200 px-1.5 py-1.5 rounded text-[10px] text-center">
                          <div className="font-semibold text-rose-700">Merge Comparison</div>
                          <div className="text-rose-500 mt-0.5">PDF_MERGE_PROMPT</div>
                          <div className="text-gray-400">2.5-pro</div>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>

                {/* Verifier section */}
                <div className="flex justify-center mt-3">
                  <div className="relative w-[700px] h-8">
                    <div className="absolute left-[15%] top-0 w-px h-5 bg-gray-400"></div>
                    <div className="absolute left-1/2 top-0 w-px h-5 bg-gray-400 -translate-x-1/2"></div>
                    <div className="absolute right-[15%] top-0 w-px h-5 bg-gray-400"></div>
                    <div className="absolute left-[15%] top-5 right-[15%] h-px bg-gray-400"></div>
                    <div className="absolute left-1/2 top-5 w-px h-3 bg-gray-400 -translate-x-1/2"></div>
                  </div>
                </div>
                <div className="flex justify-center mb-2">
                  <div className="bg-yellow-50 border-2 border-yellow-400 px-5 py-2.5 rounded-lg text-xs">
                    <span className="font-bold text-yellow-800">Verifier</span>
                    <span className="text-yellow-600 ml-2">Score-based quality check</span>
                    <span className="text-gray-500 ml-1">(gemini-2.0-flash)</span>
                  </div>
                </div>
                {/* Verifier outcomes */}
                <div className="flex justify-center mb-2">
                  <div className="relative w-[300px] h-6">
                    <div className="absolute left-1/2 top-0 w-px h-2 bg-gray-400 -translate-x-1/2"></div>
                    <div className="absolute left-[20%] top-2 right-[20%] h-px bg-gray-400"></div>
                    <div className="absolute left-[20%] top-2 w-px h-4 bg-gray-400"></div>
                    <div className="absolute right-[20%] top-2 w-px h-4 bg-gray-400"></div>
                  </div>
                </div>
                <div className="flex justify-center gap-6 mb-3">
                  <div className="bg-green-50 border border-green-300 px-3 py-1.5 rounded text-[10px] text-center">
                    <div className="font-semibold text-green-700">PASS</div>
                    <div className="text-green-500 mt-0.5">score {'>'} 0.6</div>
                  </div>
                  <div className="bg-red-50 border border-red-300 px-3 py-1.5 rounded text-[10px] text-center">
                    <div className="font-semibold text-red-700">FAIL</div>
                    <div className="text-red-500 mt-0.5">Fallback Node</div>
                  </div>
                </div>

                {/* Final response */}
                <div className="flex justify-center mb-2">
                  <div className="w-px h-4 bg-gray-400"></div>
                </div>
                <div className="flex justify-center">
                  <div className="bg-gray-800 text-white px-4 py-2 rounded-lg text-xs font-semibold">
                    Formatted Response to User
                  </div>
                </div>

                {/* Smart Question Generator notes */}
                <div className="mt-4 p-3 bg-indigo-50 border border-indigo-200 rounded-lg">
                  <p className="text-xs font-semibold text-indigo-800 mb-2">Smart Question Generator (Comparison Node)</p>
                  <div className="grid grid-cols-2 gap-3 text-[10px]">
                    <div>
                      <span className="font-semibold text-amber-700">SINGLE_POLICY:</span>
                      <span className="text-gray-600 ml-1">User asks about one policy (e.g., "copayment in tata"). Only that policy's PDF is analyzed. Formatted via SINGLE_POLICY_RESPONSE_PROMPT.</span>
                    </div>
                    <div>
                      <span className="font-semibold text-teal-700">BOTH:</span>
                      <span className="text-gray-600 ml-1">User asks about both policies (e.g., "which has better maternity?"). Both PDFs analyzed in parallel with tailored questions, then merged via PDF_MERGE_PROMPT.</span>
                    </div>
                  </div>
                </div>

                {/* Legend */}
                <div className="mt-4 pt-4 border-t border-emerald-200 flex flex-wrap gap-4 text-[10px]">
                  <div className="flex items-center gap-1.5">
                    <div className="w-3 h-3 rounded bg-amber-100 border border-amber-400"></div>
                    <span className="text-gray-600">Router (LangGraph)</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <div className="w-3 h-3 rounded bg-indigo-50 border-2 border-indigo-400"></div>
                    <span className="text-gray-600">Smart Question Generator</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <div className="w-3 h-3 rounded bg-blue-50 border border-blue-200"></div>
                    <span className="text-gray-600">General Concept</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <div className="w-3 h-3 rounded bg-green-50 border border-green-200"></div>
                    <span className="text-gray-600">Policy Analysis</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <div className="w-3 h-3 rounded bg-violet-50 border border-violet-200"></div>
                    <span className="text-gray-600">Database Query</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <div className="w-3 h-3 rounded bg-rose-50 border border-rose-200"></div>
                    <span className="text-gray-600">Comparison</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <div className="w-3 h-3 rounded bg-yellow-50 border border-yellow-400"></div>
                    <span className="text-gray-600">Verifier / Fallback</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <div className="w-3 h-3 rounded bg-orange-50 border border-orange-200"></div>
                    <span className="text-gray-600">Sub-Router</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <span className="text-gray-500 font-mono">gemini-2.0-flash</span>
                    <span className="text-gray-600">= Fast classification</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <span className="text-gray-500 font-mono">gemini-2.5-pro</span>
                    <span className="text-gray-600">= Deep reasoning</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Success/Error Messages */}
      {successMessage && (
        <div className="max-w-6xl mx-auto px-4 mt-4">
          <div className="bg-green-50 border border-green-200 text-green-700 px-4 py-3 rounded-lg">
            {successMessage}
          </div>
        </div>
      )}
      {error && (
        <div className="max-w-6xl mx-auto px-4 mt-4">
          <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg">
            {error}
          </div>
        </div>
      )}

      {/* Prompt Cards */}
      <div className="max-w-6xl mx-auto px-4 py-6 space-y-4">
        {Object.entries(prompts).map(([promptName, promptData]) => (
          <div
            key={promptName}
            className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden"
          >
            {/* Prompt Header */}
            <div
              className="px-6 py-4 cursor-pointer hover:bg-gray-50 transition-colors flex items-center justify-between"
              onClick={() => toggleExpand(promptName)}
            >
              <div className="flex-1">
                <div className="flex items-center gap-3">
                  <h3 className="font-semibold text-gray-900">
                    {promptData.metadata?.name || promptName}
                  </h3>
                  {promptData.is_custom && (
                    <span className="px-2 py-0.5 text-xs font-medium bg-blue-100 text-blue-700 rounded-full">
                      Custom
                    </span>
                  )}
                  {hasChanges(promptName) && (
                    <span className="px-2 py-0.5 text-xs font-medium bg-yellow-100 text-yellow-700 rounded-full">
                      Unsaved
                    </span>
                  )}
                </div>
                <p className="text-sm text-gray-500 mt-1">
                  {promptData.metadata?.description}
                </p>
              </div>
              <svg
                className={`w-5 h-5 text-gray-400 transform transition-transform ${
                  expandedPrompt === promptName ? 'rotate-180' : ''
                }`}
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
              </svg>
            </div>

            {/* Expanded Content */}
            {expandedPrompt === promptName && (
              <div className="px-6 pb-6 border-t border-gray-100">
                {/* Variables Info */}
                {promptData.metadata?.variables?.length > 0 && (
                  <div className="mt-4 p-3 bg-gray-50 rounded-lg">
                    <p className="text-xs font-medium text-gray-500 mb-2">Available Variables:</p>
                    <div className="flex flex-wrap gap-2">
                      {promptData.metadata.variables.map(variable => (
                        <code
                          key={variable}
                          className="px-2 py-1 text-xs bg-gray-200 text-gray-700 rounded"
                        >
                          {variable}
                        </code>
                      ))}
                    </div>
                  </div>
                )}

                {/* Version History Toggle */}
                <div className="mt-4">
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      toggleHistory(promptName);
                    }}
                    className="flex items-center gap-2 text-sm text-blue-600 hover:text-blue-700"
                  >
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                    </svg>
                    {historyOpen[promptName] ? 'Hide Version History' : 'Show Version History'}
                  </button>
                </div>

                {/* Version History Panel */}
                {historyOpen[promptName] && (
                  <div className="mt-3 p-4 bg-gray-50 rounded-lg border border-gray-200">
                    <p className="text-xs font-medium text-gray-500 mb-3">Version History:</p>
                    {loadingHistory[promptName] ? (
                      <div className="flex items-center gap-2 text-sm text-gray-500">
                        <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-gray-400"></div>
                        Loading history...
                      </div>
                    ) : histories[promptName]?.length > 0 ? (
                      <div className="space-y-2 max-h-48 overflow-y-auto">
                        {histories[promptName].map((h, idx) => (
                          <div
                            key={h.version}
                            className="flex items-center justify-between py-2 px-3 bg-white rounded border border-gray-100"
                          >
                            <div className="flex items-center gap-3">
                              <span className="text-xs font-mono bg-gray-100 px-2 py-0.5 rounded">
                                v{h.version}
                              </span>
                              <span className={`text-xs px-2 py-0.5 rounded ${
                                h.action === 'reset'
                                  ? 'bg-orange-100 text-orange-700'
                                  : 'bg-green-100 text-green-700'
                              }`}>
                                {h.action}
                              </span>
                              <span className="text-xs text-gray-500">
                                {formatDate(h.created_at)}
                              </span>
                            </div>
                            {h.action !== 'reset' && idx > 0 && (
                              <button
                                onClick={() => handleRestoreVersion(promptName, h.version)}
                                disabled={saving[promptName]}
                                className="text-xs text-blue-600 hover:text-blue-700 hover:underline disabled:opacity-50"
                              >
                                Restore
                              </button>
                            )}
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-sm text-gray-500">No version history yet. Save a custom prompt to start tracking.</p>
                    )}
                  </div>
                )}

                {/* Prompt Editor */}
                <div className="mt-4">
                  <textarea
                    value={editedPrompts[promptName] || ''}
                    onChange={(e) => handleTextChange(promptName, e.target.value)}
                    className="w-full h-96 px-4 py-3 text-sm font-mono bg-gray-50 border border-gray-200 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent resize-none"
                    placeholder="Enter prompt text..."
                  />
                </div>

                {/* Action Buttons */}
                <div className="mt-4 flex items-center justify-between">
                  <button
                    onClick={() => handleResetPrompt(promptName)}
                    disabled={saving[promptName] || !promptData.is_custom}
                    className={`px-4 py-2 text-sm font-medium rounded-lg transition-colors ${
                      promptData.is_custom
                        ? 'text-gray-600 hover:bg-gray-100'
                        : 'text-gray-400 cursor-not-allowed'
                    }`}
                  >
                    Reset to Default
                  </button>
                  <div className="flex gap-3">
                    <button
                      onClick={() => {
                        setEditedPrompts(prev => ({
                          ...prev,
                          [promptName]: prompts[promptName].current
                        }));
                      }}
                      disabled={!hasChanges(promptName)}
                      className={`px-4 py-2 text-sm font-medium rounded-lg transition-colors ${
                        hasChanges(promptName)
                          ? 'text-gray-600 hover:bg-gray-100'
                          : 'text-gray-400 cursor-not-allowed'
                      }`}
                    >
                      Discard Changes
                    </button>
                    <button
                      onClick={() => handleSavePrompt(promptName)}
                      disabled={saving[promptName] || !hasChanges(promptName)}
                      className={`px-6 py-2 text-sm font-medium text-white rounded-lg transition-colors ${
                        hasChanges(promptName)
                          ? 'bg-blue-600 hover:bg-blue-700'
                          : 'bg-gray-300 cursor-not-allowed'
                      }`}
                    >
                      {saving[promptName] ? 'Saving...' : 'Save Changes'}
                    </button>
                  </div>
                </div>
              </div>
            )}
          </div>
        ))}
      </div>

      {/* Info Box */}
      <div className="max-w-6xl mx-auto px-4 pb-8">
        <div className="bg-blue-50 border border-blue-200 rounded-xl p-4">
          <div className="flex gap-3">
            <svg className="w-5 h-5 text-blue-600 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <div className="text-sm text-blue-800">
              <p className="font-medium mb-1">How Prompt Editing Works</p>
              <ul className="list-disc list-inside space-y-1 text-blue-700">
                <li>Changes take effect immediately for new chat requests</li>
                <li>Custom prompts are persisted in the database</li>
                <li>Version history is tracked - you can restore previous versions</li>
                <li>Use the variables shown above in your prompts</li>
                <li>Test your changes by asking questions in the chat</li>
                <li>Use the Live Prompt Log to see exactly what text is sent to the LLM</li>
              </ul>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default PromptEditor;
