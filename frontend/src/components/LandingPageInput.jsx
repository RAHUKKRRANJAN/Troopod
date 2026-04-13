import { CheckCircle2, CircleX } from 'lucide-react';

function LandingPageInput({ value, onChange }) {
  const isValid = /^https?:\/\/.+/i.test(value);

  return (
    <div className="glass rounded-2xl p-5">
      <h3 className="mb-4 text-lg font-semibold text-white">Landing Page URL</h3>
      <label className="mb-2 block text-sm text-slate-300">Destination URL</label>
      <div className="relative">
        <input
          type="url"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder="https://your-landing-page.com"
          className="w-full rounded-xl border border-slate-600 bg-slate-900 px-4 py-2 pr-10 text-slate-100 outline-none focus:border-cyan-400"
        />
        <div className="absolute right-3 top-2.5">
          {value ? (
            isValid ? <CheckCircle2 className="h-5 w-5 text-emerald-400" /> : <CircleX className="h-5 w-5 text-rose-400" />
          ) : null}
        </div>
      </div>
      <p className="mt-2 text-xs text-slate-400">We'll scrape and enhance this page.</p>
    </div>
  );
}

export default LandingPageInput;
