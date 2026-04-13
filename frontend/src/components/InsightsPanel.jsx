function toneColor(tone) {
  const map = {
    urgent: 'bg-rose-600/30 text-rose-200',
    friendly: 'bg-emerald-600/30 text-emerald-200',
    professional: 'bg-sky-600/30 text-sky-200',
    playful: 'bg-fuchsia-600/30 text-fuchsia-200',
    inspirational: 'bg-indigo-600/30 text-indigo-200',
    authoritative: 'bg-amber-600/30 text-amber-100',
    empathetic: 'bg-teal-600/30 text-teal-100',
    bold: 'bg-violet-600/30 text-violet-100',
  };
  return map[tone] || 'bg-slate-700 text-slate-100';
}

function InsightsPanel({ adAnalysis, confidenceScore, warnings }) {
  if (!adAnalysis) return null;

  return (
    <div className="space-y-4">
      <div className="glass rounded-2xl p-5">
        <h3 className="text-xl font-bold text-white">Ad Insights</h3>
        <div className="mt-4 grid gap-3 md:grid-cols-2">
          <div className="rounded-xl bg-slate-900/70 p-4">
            <p className="text-xs text-slate-400">Headline</p>
            <p className="text-lg font-semibold text-white">{adAnalysis?.headline}</p>
          </div>
          <div className="rounded-xl bg-slate-900/70 p-4">
            <p className="text-xs text-slate-400">Subheadline</p>
            <p className="text-slate-100">{adAnalysis?.subheadline}</p>
          </div>
        </div>

        <div className="mt-3 grid gap-3 md:grid-cols-3">
          <div className="rounded-xl bg-slate-900/70 p-4">
            <p className="text-xs text-slate-400">Tone</p>
            <span className={`mt-1 inline-block rounded-full px-2 py-1 text-xs ${toneColor(adAnalysis?.tone)}`}>
              {adAnalysis?.tone}
            </span>
          </div>
          <div className="rounded-xl bg-slate-900/70 p-4">
            <p className="text-xs text-slate-400">Target Audience</p>
            <p className="text-slate-100">{adAnalysis?.target_audience}</p>
          </div>
          <div className="rounded-xl bg-slate-900/70 p-4">
            <p className="text-xs text-slate-400">Emotional Trigger</p>
            <p className="text-slate-100">{adAnalysis?.emotional_trigger}</p>
          </div>
        </div>

        <div className="mt-3 rounded-xl border border-cyan-700/30 bg-cyan-900/10 p-4">
          <p className="text-xs text-cyan-300">Value Proposition</p>
          <p className="text-slate-100">{adAnalysis?.value_proposition}</p>
        </div>

        <div className="mt-3 grid gap-3 md:grid-cols-2">
          <div className="rounded-xl bg-slate-900/70 p-4">
            <p className="mb-1 text-xs text-slate-400">Key Benefits</p>
            <ul className="list-disc space-y-1 pl-5 text-sm text-slate-200">
              {(adAnalysis?.key_benefits || []).map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </div>

          <div className="space-y-3 rounded-xl bg-slate-900/70 p-4">
            <div>
              <p className="mb-1 text-xs text-slate-400">Color Palette</p>
              <div className="flex flex-wrap gap-2">
                {(adAnalysis?.color_palette || []).map((hex) => (
                  <div key={hex} className="flex items-center gap-1 rounded-md bg-slate-800 px-2 py-1 text-xs text-slate-200">
                    <span className="h-4 w-4 rounded" style={{ backgroundColor: hex }} />
                    {hex}
                  </div>
                ))}
              </div>
            </div>
            <div>
              <p className="mb-1 text-xs text-slate-400">Keywords</p>
              <div className="flex flex-wrap gap-2">
                {(adAnalysis?.keywords || []).map((word) => (
                  <span key={word} className="rounded-full bg-indigo-900/60 px-2 py-1 text-xs text-indigo-100">
                    {word}
                  </span>
                ))}
              </div>
            </div>
          </div>
        </div>

        <div className="mt-4">
          <div className="mb-1 flex justify-between text-xs text-slate-300">
            <span>Confidence Score</span>
            <span>{Math.round((confidenceScore || 0) * 100)}%</span>
          </div>
          <div className="h-2 overflow-hidden rounded-full bg-slate-700">
            <div
              className="h-full gradient-btn"
              style={{ width: `${Math.round((confidenceScore || 0) * 100)}%` }}
            />
          </div>
        </div>
      </div>

      {warnings?.length > 0 && (
        <div className="rounded-2xl border border-amber-600/40 bg-amber-950/30 p-4">
          <p className="mb-2 text-sm font-semibold text-amber-200">Warnings</p>
          <ul className="list-disc space-y-1 pl-5 text-xs text-amber-100">
            {warnings.map((warning) => (
              <li key={warning}>{warning}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

export default InsightsPanel;
