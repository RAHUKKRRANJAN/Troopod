import toast from 'react-hot-toast';

function DownloadButton({ html }) {
  const downloadHtml = () => {
    const blob = new Blob([html || ''], { type: 'text/html;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'personalized-landing-page.html';
    link.click();
    URL.revokeObjectURL(url);
    toast.success('HTML downloaded successfully');
  };

  const copyHtml = async () => {
    await navigator.clipboard.writeText(html || '');
    toast.success('HTML copied to clipboard');
  };

  return (
    <div className="mt-4 flex flex-wrap gap-3">
      <button
        type="button"
        onClick={downloadHtml}
        className="gradient-btn rounded-xl px-5 py-2 text-sm font-semibold text-white transition hover:opacity-90"
      >
        ⬇️ Download Personalized HTML
      </button>
      <button
        type="button"
        onClick={copyHtml}
        className="rounded-xl border border-slate-500 bg-slate-900 px-5 py-2 text-sm font-semibold text-slate-100 hover:border-cyan-400"
      >
        📋 Copy HTML
      </button>
    </div>
  );
}

export default DownloadButton;
