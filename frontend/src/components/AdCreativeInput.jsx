import { useMemo, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import { Image, Link2, Trash2, UploadCloud } from 'lucide-react';

const MAX_BYTES = 10 * 1024 * 1024;

function AdCreativeInput({ mode, setMode, adFile, setAdFile, adUrl, setAdUrl }) {
  const [urlPreviewError, setUrlPreviewError] = useState(false);
  const [urlLoading, setUrlLoading] = useState(false);

  const onDrop = (acceptedFiles, rejectedFiles) => {
    if (acceptedFiles?.length) {
      setAdFile(acceptedFiles[0]);
      setMode('upload');
    }
    if (rejectedFiles?.length) {
      setAdFile(null);
    }
  };

  const { getRootProps, getInputProps, isDragActive, fileRejections } = useDropzone({
    onDrop,
    accept: {
      'image/jpeg': [],
      'image/png': [],
      'image/webp': [],
      'image/gif': [],
    },
    maxSize: MAX_BYTES,
    multiple: false,
  });

  const fileError = useMemo(() => {
    if (!fileRejections.length) return '';
    const err = fileRejections[0]?.errors?.[0];
    if (!err) return 'Invalid file.';
    if (err.code === 'file-too-large') return 'Image must be under 10MB.';
    if (err.code === 'file-invalid-type') return 'Only JPEG, PNG, WEBP, GIF are allowed.';
    return err.message;
  }, [fileRejections]);

  return (
    <div className="glass rounded-2xl p-5">
      <div className="mb-4 flex items-center justify-between">
        <h3 className="text-lg font-semibold text-white">Ad Creative</h3>
        <div className="rounded-xl bg-slate-900 p-1 text-sm">
          <button
            type="button"
            onClick={() => setMode('upload')}
            className={`rounded-lg px-3 py-1.5 ${mode === 'upload' ? 'bg-slate-700 text-white' : 'text-slate-300'}`}
          >
            Upload Image
          </button>
          <button
            type="button"
            onClick={() => setMode('url')}
            className={`rounded-lg px-3 py-1.5 ${mode === 'url' ? 'bg-slate-700 text-white' : 'text-slate-300'}`}
          >
            Paste URL
          </button>
        </div>
      </div>

      {mode === 'upload' ? (
        <div>
          <div
            {...getRootProps()}
            className={`cursor-pointer rounded-xl border-2 border-dashed p-8 text-center transition ${
              isDragActive ? 'border-cyan-400 bg-cyan-900/20' : 'border-slate-600 hover:border-cyan-500'
            }`}
          >
            <input {...getInputProps()} />
            <UploadCloud className="mx-auto mb-3 h-8 w-8 text-cyan-300" />
            <p className="text-sm text-slate-200">Drag and drop your ad image, or click to browse</p>
            <p className="mt-1 text-xs text-slate-400">JPEG, PNG, WEBP, GIF up to 10MB</p>
          </div>
          {fileError && <p className="mt-2 text-sm text-rose-400">{fileError}</p>}
          {adFile && (
            <div className="mt-4 rounded-xl border border-slate-700 bg-slate-900/60 p-3">
              <div className="mb-2 flex items-center justify-between text-sm">
                <span className="text-slate-200">{adFile.name}</span>
                <button
                  type="button"
                  onClick={() => setAdFile(null)}
                  className="rounded-md p-1 text-rose-400 hover:bg-rose-900/30"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
              <img src={URL.createObjectURL(adFile)} alt="Ad preview" className="max-h-48 w-full rounded-lg object-contain" />
            </div>
          )}
        </div>
      ) : (
        <div>
          <label className="mb-2 flex items-center gap-2 text-sm text-slate-300">
            <Link2 className="h-4 w-4" /> Image URL
          </label>
          <input
            type="url"
            value={adUrl}
            onChange={(e) => {
              setAdUrl(e.target.value);
              setUrlPreviewError(false);
              setUrlLoading(true);
              setMode('url');
            }}
            placeholder="https://example.com/ad-image.jpg"
            className="w-full rounded-xl border border-slate-600 bg-slate-900 px-4 py-2 text-slate-100 outline-none focus:border-cyan-400"
          />

          {adUrl && !urlPreviewError && (
            <div className="mt-4 overflow-hidden rounded-xl border border-slate-700">
              {urlLoading && <p className="p-2 text-xs text-slate-300">Loading preview...</p>}
              <img
                src={adUrl}
                alt="URL preview"
                onLoad={() => setUrlLoading(false)}
                onError={() => {
                  setUrlLoading(false);
                  setUrlPreviewError(true);
                }}
                className="max-h-52 w-full object-contain"
              />
            </div>
          )}
          {urlPreviewError && (
            <p className="mt-2 text-sm text-rose-400">Unable to load image from URL. Please check the link.</p>
          )}
          <div className="mt-4 rounded-lg bg-slate-900/60 p-3 text-xs text-slate-400">
            <div className="flex items-center gap-2">
              <Image className="h-4 w-4" />
              A valid image URL should be publicly accessible.
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default AdCreativeInput;
