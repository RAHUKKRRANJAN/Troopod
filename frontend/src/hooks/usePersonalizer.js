import { useMemo, useState } from 'react';
import { personalizeContent } from '../api/client';

function usePersonalizer() {
  const [adFile, setAdFile] = useState(null);
  const [adUrl, setAdUrl] = useState('');
  const [adInputMode, setAdInputMode] = useState('upload');
  const [landingPageUrl, setLandingPageUrl] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [loadingStep, setLoadingStep] = useState(0);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const isFormValid = useMemo(() => {
    const urlOk = /^https?:\/\/.+/i.test(landingPageUrl);
    const adOk = adInputMode === 'upload' ? !!adFile : /^https?:\/\/.+/i.test(adUrl);
    return urlOk && adOk;
  }, [adFile, adInputMode, adUrl, landingPageUrl]);

  const mapError = (message) => {
    const lower = (message || '').toLowerCase();
    if (lower.includes('invalid_api_key') || lower.includes('incorrect api key')) {
      return 'OpenAI API key invalid hai. backend/.env me valid OPENAI_API_KEY set karke backend restart karo.';
    }
    if (lower.includes('rate limit')) {
      return 'OpenAI rate limit hit hua hai. Thodi der baad retry karo.';
    }
    if (lower.includes('network') || lower.includes('connect')) {
      return 'Unable to connect to server. Please try again.';
    }
    if (lower.includes('fetch the landing page') || lower.includes('page')) {
      return 'Could not fetch the landing page. Check the URL and try again.';
    }
    if (lower.includes('ai') || lower.includes('analysis')) {
      return 'AI analysis failed. Please try again in a moment.';
    }
    if (lower.includes('validation') || lower.includes('invalid')) {
      return `Validation error: ${message}`;
    }
    return message || 'Something went wrong. Please retry.';
  };

  const handleGenerate = async () => {
    setError(null);
    setResult(null);
    setIsLoading(true);
    setLoadingStep(1);

    const timers = [
      setTimeout(() => setLoadingStep(2), 1500),
      setTimeout(() => setLoadingStep(3), 3000),
      setTimeout(() => setLoadingStep(4), 8000),
    ];

    try {
      const formData = new FormData();
      formData.append('landing_page_url', landingPageUrl);
      if (adInputMode === 'upload' && adFile) {
        formData.append('ad_image', adFile);
      }
      if (adInputMode === 'url' && adUrl) {
        formData.append('ad_image_url', adUrl);
      }

      const data = await personalizeContent(formData);
      setResult(data);
    } catch (err) {
      setError(mapError(err.message));
    } finally {
      timers.forEach(clearTimeout);
      setIsLoading(false);
      setLoadingStep(0);
    }
  };

  const handleReset = () => {
    setAdFile(null);
    setAdUrl('');
    setLandingPageUrl('');
    setResult(null);
    setError(null);
    setLoadingStep(0);
    setIsLoading(false);
    setAdInputMode('upload');
  };

  return {
    adFile,
    setAdFile,
    adUrl,
    setAdUrl,
    adInputMode,
    setAdInputMode,
    landingPageUrl,
    setLandingPageUrl,
    isLoading,
    loadingStep,
    result,
    error,
    isFormValid,
    handleGenerate,
    handleReset,
  };
}

export default usePersonalizer;
