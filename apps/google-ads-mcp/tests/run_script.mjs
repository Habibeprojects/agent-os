import fs from 'node:fs';
import vm from 'node:vm';

const [scriptPath, statePath] = process.argv.slice(2);
const state = JSON.parse(fs.readFileSync(statePath, 'utf8'));
const ads = state.ads;
ads.searched = [];
ads.mutated = false;
ads.mutate_calls = [];
const norm = q => String(q).split(/\s+/).join(' ').trim();

function sheet(name) {
  const data = state.tabs[name];
  const range = (r, c, nr = 1, nc = 1) => ({
    setValues(vals) {
      if (vals.length !== nr || vals.some(v => v.length !== nc)) throw new Error('setValues size mismatch on ' + name);
      vals.forEach((row, i) => row.forEach((v, j) => this.put(r + i, c + j, v)));
    },
    setValue(v) { this.put(r, c, v); if (v === 'running') ads.claimed = (ads.claimed || 0) + 1; },
    getValue: () => ((data[r - 1] || [])[c - 1] ?? ''),
    put(rr, cc, v) {
      if (typeof v === 'string' && /^[=+]/.test(v)) throw new Error('a formula-like string was written to ' + name + ': ' + v.slice(0, 40));
      while (data.length < rr) data.push([]);
      while (data[rr - 1].length < cc) data[rr - 1].push('');
      data[rr - 1][cc - 1] = v;
    },
    clearContent() {
      for (let i = r; i < r + nr && i <= data.length; i++) for (let j = c; j < c + nc && j <= data[i - 1].length; j++) data[i - 1][j - 1] = '';
      while (data.length && data[data.length - 1].every(x => x === '')) data.pop();
    }
  });
  return {
    getDataRange: () => ({getValues: () => {
      const w = Math.max(1, ...data.map(r => r.length));
      return data.length ? data.map(r => r.concat(Array(w - r.length).fill(''))) : [['']];
    }}),
    getLastRow: () => data.length,
    getRange: range
  };
}

const sandbox = {
  console,
  SpreadsheetApp: {flush: () => { ads.flushed = (ads.flushed || 0) + 1; }, openById: id => {
    if (id !== state.sheet_id) throw new Error('unknown sheet ' + id);
    return {
      getSheetByName: n => (state.tabs[n] ? sheet(n) : null),
      insertSheet: n => { state.tabs[n] = []; return sheet(n); }
    };
  }},
  Utilities: {formatDate: (d) => {
    const p = n => String(n).padStart(2, '0');
    return d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate());
  }},
  AdsApp: {
    getExecutionInfo: () => ({isPreview: () => !!ads.preview}),
    currentAccount: () => ({getCustomerId: () => ads.customer, getName: () => 'Client A', getCurrencyCode: () => 'MAD', getTimeZone: () => 'Africa/Casablanca'}),
    search: q => {
      ads.searched.push(q);
      const hit = (ads.mutated ? ads.after : ads.before)[norm(q)];
      if (hit === undefined) throw new Error('QueryError.UNRECOGNIZED_FIELD: no fake rows for this query');
      if (hit && hit.__error) throw new Error(hit.__error);
      let i = 0;
      return {hasNext: () => i < hit.length, next: () => hit[i++]};
    },
    mutateAll: (ops, opts) => {
      if (!ads.preview && !ads.flushed) throw new Error('mutate before the queue row was claimed');
      if (ads.crash) throw ads.crash;
      ads.mutate_calls.push({ops, opts});
      const fail = ads.fail_mutate;
      if (!fail && !ads.preview) ads.mutated = true;
      return ops.map((op, i) => {
        const b = op[Object.keys(op)[0]];
        return {
          isSuccessful: () => !fail,
          getErrorMessages: () => (fail ? [fail] : []),
          getResourceName: () => (fail ? null : b.update ? b.update.resourceName : 'customers/' + ads.customer.replace(/\D/g, '') + '/new/' + (9000 + i))
        };
      });
    }
  }
};
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(scriptPath, 'utf8') + '\nmain();', sandbox);
fs.writeFileSync(statePath, JSON.stringify(state));
