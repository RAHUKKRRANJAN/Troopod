import { useState } from 'react';
import { Panel, PanelGroup, PanelResizeHandle } from 'react-resizable-panels';

function SideBySideView({ originalHtml, personalizedHtml, changesSummary, croImprovements }) {
  const [mobileTab, setMobileTab] = useState('original');
  const [showChanges, setShowChanges] = useState(true);
  const [showCro, setShowCro] = useState(true);

  const iframeProps = {
    sandbox: 'allow-scripts allow-same-origin allow-forms',
    className: 'h-[500px] w-full rounded-b-xl border-0 bg-white',
  };

  return (
    <div className="space-y-4">
      <div className="hidden md:block glass rounded-2xl overflow-hidden">
        <PanelGroup direction="horizontal">
          <Panel defaultSize={50} minSize={30}>
            <div className="border-r border-slate-700">
              <div className="bg-slate-900/70 px-4 py-2 text-sm font-medium text-slate-100">📄 Original Page</div>
              {originalHtml ? (
                <iframe title="Original" srcDoc={originalHtml} {...iframeProps} />
              ) : (
                <div className="p-6 text-sm text-slate-300">Preview unavailable - download to view.</div>
              )}
            </div>
          </Panel>
          <PanelResizeHandle className="w-1 bg-slate-700 hover:bg-cyan-500" />
          <Panel defaultSize={50} minSize={30}>
            <div>
              <div className="flex items-center justify-between bg-slate-900/70 px-4 py-2 text-sm font-medium text-slate-100">
                <span>✨ Personalized Page</span>
                <span className="rounded-full bg-emerald-700/40 px-2 py-0.5 text-xs text-emerald-300">AI Enhanced</span>
              </div>
              {personalizedHtml ? (
                <iframe title="Personalized" srcDoc={personalizedHtml} {...iframeProps} />
              ) : (
                <div className="p-6 text-sm text-slate-300">Preview unavailable - download to view.</div>
              )}
            </div>
          </Panel>
        </PanelGroup>
      </div>

      <div className="md:hidden glass rounded-2xl overflow-hidden">
        <div className="flex bg-slate-900/70">
          <button
            type="button"
            className={`flex-1 px-4 py-2 text-sm ${mobileTab === 'original' ? 'bg-slate-700 text-white' : 'text-slate-300'}`}
            onClick={() => setMobileTab('original')}
          >
            Original
          </button>
          <button
            type="button"
            className={`flex-1 px-4 py-2 text-sm ${mobileTab === 'personalized' ? 'bg-slate-700 text-white' : 'text-slate-300'}`}
            onClick={() => setMobileTab('personalized')}
          >
            Personalized
          </button>
        </div>
        {((mobileTab === 'original' ? originalHtml : personalizedHtml) || '').trim() ? (
          <iframe
            title="MobilePreview"
            srcDoc={mobileTab === 'original' ? originalHtml : personalizedHtml}
            sandbox="allow-scripts allow-same-origin allow-forms"
            className="h-[500px] w-full border-0 bg-white"
          />
        ) : (
          <div className="p-6 text-sm text-slate-300">Preview unavailable - download to view.</div>
        )}
      </div>

      <div className="glass rounded-2xl p-4">
        <button type="button" onClick={() => setShowChanges((v) => !v)} className="text-sm text-cyan-200">
          {showChanges ? 'Hide' : 'Show'} Changes Made
        </button>
        {showChanges && (
          <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-slate-300">
            {(changesSummary || []).map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        )}

        <button type="button" onClick={() => setShowCro((v) => !v)} className="mt-4 text-sm text-cyan-200">
          {showCro ? 'Hide' : 'Show'} CRO Improvements
        </button>
        {showCro && (
          <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-slate-300">
            {(croImprovements || []).map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}

export default SideBySideView;
