const steps = [
  'Analyzing ad creative',
  'Fetching landing page',
  'Personalizing content',
  'Validating output',
];

function ProcessingStatus({ activeStep }) {
  const estimated = Math.max(5, 24 - activeStep * 5);

  return (
    <div className="glass mt-6 rounded-2xl p-5">
      <p className="mb-3 text-sm text-cyan-200">Our AI is reading your ad like a senior copywriter would...</p>
      <div className="space-y-2">
        {steps.map((label, idx) => {
          const isDone = activeStep > idx + 1;
          const isActive = activeStep === idx + 1;
          return (
            <div key={label} className="flex items-center gap-3 rounded-lg bg-slate-900/60 px-3 py-2">
              <span className="text-lg">
                {isDone ? '✅' : isActive ? '🌀' : idx === 0 ? '🔍' : idx === 1 ? '🌐' : idx === 2 ? '🧠' : '✅'}
              </span>
              <span className={`text-sm ${isActive ? 'text-cyan-200' : 'text-slate-300'}`}>{label}</span>
            </div>
          );
        })}
      </div>
      <p className="mt-3 text-xs text-slate-400">Estimated time remaining: ~{estimated}s</p>
    </div>
  );
}

export default ProcessingStatus;
