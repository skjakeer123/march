const DEFAULT_TIMEOUT = 30000; // Increased from 15s to 30s for better reliability
const DEFAULT_RETRIES = 1;
const DEFAULT_RETRY_DELAY = 500;
const RETRY_STATUS_CODES = [408, 409, 425, 429, 500, 502, 503, 504];

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

const createAbortError = () => new DOMException('Request timed out', 'AbortError');

export async function apiRequest(url, options = {}, config = {}) {
  const {
    timeout = DEFAULT_TIMEOUT,
    retries = DEFAULT_RETRIES,
    retryDelay = DEFAULT_RETRY_DELAY,
    retryOn = RETRY_STATUS_CODES,
  } = config;

  let lastError = null;

  for (let attempt = 0; attempt <= retries; attempt += 1) {
    const controller = new AbortController();
    let timeoutId;

    const externalSignal = options.signal;
    let cleanupExternalAbort;

    if (externalSignal) {
      if (externalSignal.aborted) {
        throw externalSignal.reason || new DOMException('Aborted', 'AbortError');
      }

      const abortHandler = () => controller.abort(externalSignal.reason);
      externalSignal.addEventListener('abort', abortHandler, { once: true });
      cleanupExternalAbort = () => externalSignal.removeEventListener('abort', abortHandler);
    }

    try {
      // Create timeout promise that rejects
      const timeoutPromise = new Promise((_, reject) => {
        timeoutId = setTimeout(() => {
          controller.abort();
          reject(createAbortError());
        }, timeout);
      });

      // Race fetch against timeout
      const fetchPromise = fetch(url, {
        ...options,
        signal: controller.signal,
      });

      const response = await Promise.race([fetchPromise, timeoutPromise]);

      // Fetch won the race - clean up immediately
      clearTimeout(timeoutId);
      cleanupExternalAbort?.();

      if (!response.ok) {
        if (retryOn.includes(response.status) && attempt < retries) {
          lastError = new Error(`HTTP error! status: ${response.status}`);
          lastError.status = response.status;
          await sleep(retryDelay * Math.pow(2, attempt));
          continue;
        }

        const error = new Error(`HTTP error! status: ${response.status}`);
        error.status = response.status;
        try {
          error.body = await response.json();
        } catch (_) {
          // response body not JSON, ignore
        }
        throw error;
      }

      return response;
    } catch (error) {
      clearTimeout(timeoutId);
      cleanupExternalAbort?.();

      const status = error.status;
      const isAbortError = error.name === 'AbortError';
      const isNetworkError = status === undefined;
      const canRetry = attempt < retries && (isAbortError || isNetworkError || (status && retryOn.includes(status)));
      
      // Log abort errors for debugging
      if (isAbortError && !canRetry) {
        console.warn('⚠️ Request aborted after timeout. Consider increasing timeout for long-running operations.');
      }

      if (!canRetry) {
        throw error;
      }

      lastError = error;
      await sleep(retryDelay * Math.pow(2, attempt));
    }
  }

  throw lastError;
}

export async function apiRequestJSON(url, options = {}, config = {}) {
  const response = await apiRequest(url, options, config);
  const contentType = response.headers.get('content-type') || '';

  if (contentType.includes('application/json')) {
    return response.json();
  }

  return response.text();
}

export function withJsonBody(body, options = {}) {
  return {
    method: 'POST',
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    body: JSON.stringify(body),
  };
}

