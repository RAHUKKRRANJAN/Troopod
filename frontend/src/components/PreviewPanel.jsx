import CodeMirror from '@uiw/react-codemirror';
import { html } from '@codemirror/lang-html';

function PreviewPanel({ htmlContent }) {
  return (
    <div className="glass rounded-2xl p-4">
      <h4 className="mb-2 text-sm font-semibold text-slate-200">Personalized HTML Code</h4>
      <CodeMirror
        value={htmlContent || ''}
        height="280px"
        extensions={[html()]}
        editable={false}
        theme="dark"
        basicSetup={{ lineNumbers: true, foldGutter: true }}
      />
    </div>
  );
}

export default PreviewPanel;
