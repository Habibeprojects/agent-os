// Run after window.__prog.finished is true. Getting data OUT of the pane:
//   - Skool's CSP blocks fetch() to a localhost receiver, and navigator.clipboard.writeText is denied.
//   - What works: a real button whose click handler does textarea + document.execCommand('copy').
// 1) run this script  2) find the button by text (find "COPY PAYLOAD") and click it with its ref
// 3) on the host: PowerShell  Get-Clipboard -Raw  -> write UTF-8 (no BOM) to <project>/_payload.json
// (the clipboard limit is fine for ~100 KB per 100 lessons; a page can also copy chunks if it ever fails)
if (!window.__prog || !window.__prog.finished) throw new Error('scrape not finished: ' + JSON.stringify(window.__prog));
let b = document.getElementById('__cpbtn'); if (b) b.remove();
b = document.createElement('button');
b.id = '__cpbtn'; b.textContent = 'COPY PAYLOAD';
b.style.cssText = 'position:fixed;top:10px;left:10px;z-index:999999;padding:12px;background:#0a0;color:#fff';
b.onclick = () => {
  const ta = document.createElement('textarea');
  ta.value = JSON.stringify(window.__payload);
  document.body.appendChild(ta); ta.select();
  const ok = document.execCommand('copy'); ta.remove();
  b.textContent = ok ? 'COPIED' : 'FAILED';
};
document.body.appendChild(b);
({ lessons: window.__payload.lessons.length, locked: window.__payload.locked.length, bytes: JSON.stringify(window.__payload).length, failures: window.__prog.fail })
