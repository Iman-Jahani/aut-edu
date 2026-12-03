"use client";

import CodeMirror from "@uiw/react-codemirror";
import { python } from "@codemirror/lang-python";
import { indentUnit } from "@codemirror/language";
import { EditorState } from "@codemirror/state";
import { dracula } from "@uiw/codemirror-theme-dracula";

// 4-space indentation: Enter after "def f(x):" indents by 4, Tab indents, Shift+Tab dedents.
const extensions = [python(), indentUnit.of("    "), EditorState.tabSize.of(4)];

/**
 * A real code editor (syntax colours, line numbers, auto-indent after ":", Tab, auto-closing brackets, pasting works
 * as in any editor) for the Python the teacher writes in exercise settings: checker, generate(rng), solve(*args).
 * Always left-to-right even inside the right-to-left page.
 */
export default function PyCodeEditor({
  value,
  onChange,
  placeholder,
  minHeight = "130px",
  maxHeight = "420px",
}: {
  value: string;
  onChange: (v: string) => void;
  placeholder?: string;
  minHeight?: string;
  maxHeight?: string;
}) {
  return (
    <div dir="ltr" className="rounded-lg overflow-hidden border border-line text-left text-[13px]">
      <CodeMirror
        value={value}
        onChange={onChange}
        theme={dracula}
        extensions={extensions}
        indentWithTab
        placeholder={placeholder}
        minHeight={minHeight}
        maxHeight={maxHeight}
        basicSetup={{ lineNumbers: true, autocompletion: true, closeBrackets: true, indentOnInput: true, highlightActiveLine: true, tabSize: 4 }}
      />
    </div>
  );
}
