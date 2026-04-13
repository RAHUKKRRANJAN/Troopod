import AdCreativeInput from '../components/AdCreativeInput';
import LandingPageInput from '../components/LandingPageInput';
import ProcessingStatus from '../components/ProcessingStatus';
import SideBySideView from '../components/SideBySideView';
import InsightsPanel from '../components/InsightsPanel';
import DownloadButton from '../components/DownloadButton';
import PreviewPanel from '../components/PreviewPanel';
import usePersonalizer from '../hooks/usePersonalizer';

function HomePage() {
  const {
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
  } = usePersonalizer();

  return (
    <div className="mx-auto min-h-screen max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <header className="mb-6 text-center">
        <h1 className="text-3xl font-extrabold text-white sm:text-4xl">Troopod AI Personalizer</h1>
        <p className="mt-2 text-slate-300">Match your ads. Convert more.</p>
      </header>

      <section className="grid gap-4 md:grid-cols-2">
        <AdCreativeInput
          mode={adInputMode}
          setMode={setAdInputMode}
          adFile={adFile}
          setAdFile={setAdFile}
          adUrl={adUrl}
          setAdUrl={setAdUrl}
        />
        <LandingPageInput value={landingPageUrl} onChange={setLandingPageUrl} />
      </section>

      <section className="mt-5">
        <button
          type="button"
          disabled={!isFormValid || isLoading}
          onClick={handleGenerate}
          className="gradient-btn w-full rounded-xl px-6 py-3 text-base font-bold text-white shadow-glow transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {isLoading ? 'Generating personalized page...' : '✨ Generate Personalized Landing Page'}
        </button>
        <button
          type="button"
          onClick={handleReset}
          className="mt-2 w-full rounded-xl border border-slate-600 px-4 py-2 text-sm text-slate-200 hover:border-cyan-400"
        >
          Reset
        </button>
      </section>

      {isLoading && <ProcessingStatus activeStep={loadingStep} />}
      {error && <div className="mt-4 rounded-xl border border-rose-500/40 bg-rose-950/40 p-3 text-sm text-rose-200">{error}</div>}

      {result && (
        <section className="mt-8 space-y-5">
          <InsightsPanel
            adAnalysis={result?.ad_analysis}
            confidenceScore={result?.confidence_score}
            warnings={result?.warnings}
          />

          <SideBySideView
            originalHtml={result?.original_html || result?.sections_modified?.[0]?.original_html || result?.personalized_html}
            personalizedHtml={result?.personalized_html}
            changesSummary={result?.changes_summary}
            croImprovements={result?.cro_improvements}
          />

          <PreviewPanel htmlContent={result?.personalized_html} />
          <DownloadButton html={result?.personalized_html} />
        </section>
      )}

      <footer className="mt-8 border-t border-slate-700 pt-4 text-center text-sm text-slate-400">
        Powered by GPT-4o Vision | Built for Troopod
      </footer>
    </div>
  );
}

export default HomePage;
