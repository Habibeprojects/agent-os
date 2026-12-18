// Helpers for LinkedIn's post composer (TipTap/ProseMirror editor). Paste this whole file into one
// javascript_tool call on linkedin.com, then call the functions in later calls. Nothing here clicks Post.
//
//   LI.catchFileInputs()            before clicking "Photo"/"Video": stops the native file dialog and tags the input
//   LI.setBlocks([...])             the post text, one entry per paragraph block ("\n" inside a block = new line)
//   LI.pasteBlock(i)                pastes block i at the cursor (press Enter twice with the computer tool between blocks)
//   LI.verify()                     compares the editor paragraphs with the blocks: {n, expected, match, diff}
//   LI.setTextarea(value)           sets the visible textarea (alt text) through the native setter
//   LI.pasteComment(text)           pastes into the focused comment box (Shift+Enter for new lines there)
window.LI = (() => {
  let blocks = [];
  const editor = () => document.querySelector('.tiptap.ProseMirror[contenteditable=true]');
  return {
    catchFileInputs() {
      if (window.__liCaught) return 'already installed';
      const orig = HTMLInputElement.prototype.click;
      HTMLInputElement.prototype.click = function () {
        if (this.type === 'file') {
          this.id = this.id || 'liCaughtFile';
          this.style.display = 'block';
          if (!this.isConnected) document.body.appendChild(this);
          window.__liCaught = this;
          return;
        }
        return orig.call(this);
      };
      window.__liCaught = null;
      return 'installed';
    },
    caught() { const c = window.__liCaught; return c ? { accept: c.accept, multiple: c.multiple } : null; },
    setBlocks(b) { blocks = b; return blocks.length; },
    pasteBlock(i) {
      const ed = editor();
      if (!ed) return 'NO EDITOR';
      ed.focus();
      const dt = new DataTransfer();
      dt.setData('text/plain', blocks[i]);
      ed.dispatchEvent(new ClipboardEvent('paste', { clipboardData: dt, bubbles: true, cancelable: true }));
      return 'ok ' + i;
    },
    verify() {
      const ed = editor();
      if (!ed) return { error: 'NO EDITOR' };
      const got = [...ed.querySelectorAll('p')].map((p) => p.innerText.trim());
      const expected = blocks.join('\n\n').split('\n');
      const diff = got.map((p, i) => (p === expected[i] ? null : [i, p, expected[i]])).filter(Boolean).slice(0, 5);
      return { n: got.length, expected: expected.length, match: got.join('\n') === expected.join('\n'), diff };
    },
    setTextarea(value) {
      const ta = [...document.querySelectorAll('textarea')].find((t) => t.offsetParent);
      if (!ta) return 'NO VISIBLE TEXTAREA';
      Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set.call(ta, value);
      ta.dispatchEvent(new Event('input', { bubbles: true }));
      ta.dispatchEvent(new Event('change', { bubbles: true }));
      return ta.value === value ? 'ok ' + value.length : 'MISMATCH';
    },
    pasteComment(text) {
      const ed = document.activeElement;
      if (!ed || !ed.isContentEditable) return 'FOCUS THE COMMENT BOX FIRST';
      const dt = new DataTransfer();
      dt.setData('text/plain', text);
      ed.dispatchEvent(new ClipboardEvent('paste', { clipboardData: dt, bubbles: true, cancelable: true }));
      return ed.innerText.trim() === text.trim() ? 'ok' : 'CHECK: ' + ed.innerText.slice(0, 80);
    },
  };
})();
'LI ready';
