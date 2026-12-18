// Ads MCP bridge, version 2. Source: google-ads-mcp/ads_script.js. Change it there, then paste again.
// Every run: (1) applies changes the owner approved, from the sheet's queue; (2) runs the queries on the
// sheet's standing list and writes the rows back. It never removes anything. A queue row is marked
// 'running' before Google is called, and an id runs once even if its row is there twice, so a second or
// interrupted run can never apply it twice. Once Google was called, an error is 'unknown', never 'failed'.
const SHEET_ID = '__SHEET_ID__';
const CUSTOMER_ID = '__CUSTOMER_ID__';
const MAX_DAILY_BUDGET_MICROS = __MAX_DAILY_BUDGET_MICROS__;
const VERSION = '2';
const CHUNK = 40000;
const MAX_RESULT_CHARS = 2000000;
const STALE_SECONDS = 7 * 86400;
const QUEUE_MAX_AGE_SECONDS = 3 * 3600;
const MAX_UPDATES = 25;
const MAX_OPS = 900;
const ALLOWED = ['campaignOperation', 'campaignBudgetOperation', 'adGroupOperation', 'adGroupAdOperation',
  'adGroupCriterionOperation', 'campaignCriterionOperation', 'assetOperation', 'campaignAssetOperation', 'adGroupAssetOperation'];
const HEADERS = {
  meta: ['key', 'value'],
  standing: ['key', 'query', 'core', 'added', 'last_asked'],
  results: ['key', 'part', 'parts', 'status', 'ran_at', 'rows', 'chunk'],
  queue: ['id', 'customer_id', 'created', 'status', 'approval', 'note', 'n_ops', 'done_at', 'result', 'preview'],
  payloads: ['id', 'part', 'parts', 'chunk']
};

function main() {
  const ss = SpreadsheetApp.openById(SHEET_ID);
  const now = Math.floor(Date.now() / 1000);
  const preview = AdsApp.getExecutionInfo().isPreview();
  const account = AdsApp.currentAccount();
  const cid = String(account.getCustomerId()).replace(/\D/g, '');
  const meta = {script_version: VERSION, customer_id: cid, account_name: account.getName(), currency: account.getCurrencyCode(),
    timezone: account.getTimeZone(), last_run_start: now, last_run_mode: preview ? 'preview' : 'run', last_error: ''};
  if (cid !== CUSTOMER_ID) {
    meta.last_error = 'This script is set up for account ' + CUSTOMER_ID + ' and was run in ' + cid + '. Nothing done.';
    writeMeta(ss, meta);
    return;
  }
  try {
    meta.queue = runQueue(ss, now, preview);
  } catch (e) {
    meta.last_error = 'queue: ' + msg(e);
  }
  try {
    const s = runStanding(ss, now, account.getTimeZone());
    meta.queries_ok = s.ok;
    meta.queries_failed = s.failed;
  } catch (e) {
    meta.last_error = (meta.last_error ? meta.last_error + ' | ' : '') + 'queries: ' + msg(e);
  }
  meta.last_run_end = Math.floor(Date.now() / 1000);
  writeMeta(ss, meta);
}

function msg(e) {
  return String(e && e.message ? e.message : e).slice(0, 1500);
}

function plain(s) {
  s = String(s);
  return /^[=+\-@']/.test(s) ? ' ' + s : s;
}

function tab(ss, name) {
  let sh = ss.getSheetByName(name);
  if (!sh) {
    sh = ss.insertSheet(name);
    sh.getRange(1, 1, 1, HEADERS[name].length).setValues([HEADERS[name]]);
  }
  return sh;
}

function body(sh) {
  const v = sh.getDataRange().getValues();
  return v.length > 1 ? v.slice(1) : [];
}

function writeMeta(ss, meta) {
  const sh = tab(ss, 'meta');
  const rows = Object.keys(meta).map(k => [k, typeof meta[k] === 'number' ? meta[k] : plain(meta[k])]);
  if (sh.getLastRow() > 1) sh.getRange(2, 1, sh.getLastRow() - 1, 2).clearContent();
  sh.getRange(2, 1, rows.length, 2).setValues(rows);
}

function split(text) {
  const out = [];
  for (let i = 0; i < Math.max(text.length, 1); i += CHUNK) out.push('J:' + text.slice(i, i + CHUNK));
  return out;
}

function join(parts) {
  return parts.map(p => String(p).indexOf('J:') === 0 ? String(p).slice(2) : String(p)).join('');
}

function resolveDates(query, tz) {
  return String(query).replace(/\{\{TODAY(?:-(\d+))?\}\}/g, (m, n) =>
    Utilities.formatDate(new Date(Date.now() - Number(n || 0) * 86400000), tz, 'yyyy-MM-dd'));
}

function fetchRows(query) {
  const it = AdsApp.search(query);
  const rows = [];
  while (it.hasNext()) rows.push(it.next());
  return rows;
}

function runStanding(ss, now, tz) {
  const out = [];
  let ok = 0;
  let failed = 0;
  body(tab(ss, 'standing')).forEach(r => {
    const key = String(r[0] || '');
    const query = String(r[1] || '');
    if (!key || !query) return;
    const asked = Number(r[4] || r[3] || 0);
    if (String(r[2]) !== '1' && now - asked > STALE_SECONDS) return;
    let status = 'ok';
    let text;
    let n = 0;
    try {
      const rows = fetchRows(resolveDates(query, tz));
      n = rows.length;
      text = JSON.stringify(rows);
      if (text.length > MAX_RESULT_CHARS) {
        status = 'error';
        text = JSON.stringify({error: 'Result too large (' + n + ' rows). Narrow the query: fewer fields, a shorter range or a LIMIT.'});
      }
    } catch (e) {
      status = 'error';
      text = JSON.stringify({error: msg(e)});
    }
    if (status === 'ok') ok++; else failed++;
    const parts = split(text);
    parts.forEach((p, i) => out.push([key, i + 1, parts.length, status, now, n, p]));
  });
  const sh = tab(ss, 'results');
  if (out.length) sh.getRange(2, 1, out.length, HEADERS.results.length).setValues(out);
  const extra = sh.getLastRow() - 1 - out.length;
  if (extra > 0) sh.getRange(2 + out.length, 1, extra, HEADERS.results.length).clearContent();
  return {ok: ok, failed: failed};
}

function camel(s) {
  return s.replace(/_([a-z0-9])/g, (m, c) => c.toUpperCase());
}

function pick(row, path) {
  let cur = row;
  const segs = String(path).split('.');
  for (let i = 0; i < segs.length; i++) {
    if (cur === null || cur === undefined || typeof cur !== 'object') return undefined;
    cur = cur[camel(segs[i])];
  }
  return cur === null ? undefined : cur;
}

function readCheck(check, fallback) {
  const rows = fetchRows(check.query);
  if (!rows.length) return null;
  const v = pick(rows[0], check.path);
  return v === undefined ? fallback : String(v);
}

function hasRemoved(x) {
  if (x === 'REMOVED') return true;
  if (x && typeof x === 'object') return Object.keys(x).some(k => hasRemoved(x[k]));
  return false;
}

function guard(items) {
  let updates = 0;
  let total = 0;
  for (let i = 0; i < items.length; i++) {
    const ops = items[i].ops || [];
    if (items[i].check) updates++;
    for (let j = 0; j < ops.length; j++) {
      total++;
      const keys = Object.keys(ops[j] || {});
      if (keys.length !== 1 || ALLOWED.indexOf(keys[0]) < 0) return 'operation type not allowed: ' + keys.join(',');
      const b = ops[j][keys[0]] || {};
      const verbs = Object.keys(b).filter(k => k !== 'updateMask');
      if (verbs.length !== 1 || (verbs[0] !== 'create' && verbs[0] !== 'update')) return 'only create and update are allowed, got: ' + verbs.join(',');
      if (hasRemoved(b)) return 'this script never removes anything';
      if (b.update && !items[i].check) return 'a change to a live item without its before-value';
      if (keys[0] === 'campaignOperation' && b.create && b.create.status !== 'PAUSED') return 'a new campaign must start paused';
      if (keys[0] === 'campaignBudgetOperation' && (b.create || b.update).totalAmountMicros !== undefined) return 'only daily budgets are allowed';
      if (keys[0] === 'campaignBudgetOperation') {
        const amount = Number((b.create || b.update).amountMicros || 0);
        const lowers = b.update && items[i].check && Number(items[i].check.before_raw) >= amount;
        if (amount > MAX_DAILY_BUDGET_MICROS && !lowers) return 'daily budget ' + amount / 1e6 + ' is above the script limit ' + MAX_DAILY_BUDGET_MICROS / 1e6;
      }
    }
  }
  if (!total) return 'no operations';
  if (updates > MAX_UPDATES) return updates + ' changes to live items (max ' + MAX_UPDATES + ')';
  if (total > MAX_OPS) return total + ' operations (max ' + MAX_OPS + ')';
  return '';
}

function moneyCheck(items, ceiling, purses) {
  const on = {};
  const purse = {};
  const daily = {};
  const sum = () => {
    const used = {};
    Object.keys(on).forEach(id => { if (on[id]) used[purse[id]] = daily[purse[id]]; });
    return Object.keys(used).reduce((t, p) => t + used[p], 0);
  };
  fetchRows("SELECT campaign.id, campaign.status, campaign.campaign_budget, campaign_budget.amount_micros FROM campaign WHERE campaign.status != 'REMOVED'").forEach(r => {
    const id = String(r.campaign.id);
    on[id] = r.campaign.status === 'ENABLED';
    purse[id] = String(r.campaign.campaignBudget);
    daily[purse[id]] = Number(r.campaignBudget.amountMicros || 0);
  });
  for (const id in purses || {}) {
    if (purse[id] && Math.abs(daily[purse[id]] - Number(purses[id])) > 5000) return 'the daily budget of campaign ' + id + ' is now ' + daily[purse[id]] / 1e6 + ', not ' + purses[id] / 1e6;
  }
  const before = sum();
  let blind = '';
  items.forEach(it => (it.ops || []).forEach(o => {
    const budget = (o.campaignBudgetOperation || {}).update;
    const camp = (o.campaignOperation || {}).update;
    if (budget && budget.amountMicros !== undefined) daily[budget.resourceName] = Number(budget.amountMicros);
    if (camp && camp.status) on[String(camp.resourceName).split('/').pop()] = camp.status === 'ENABLED';
  }));
  const total = sum();
  if (ceiling === null || ceiling === undefined) return total > before + 5000 ? 'it raises the spending and has no approved limit' : '';
  return total > Number(ceiling) + 5000 ? 'all budgets together would be ' + total / 1e6 + ' per day, the approved limit is ' + ceiling / 1e6 : '';
}

function processItem(row, payloadText, now, preview, claim) {
  if (String(row[1]).replace(/\D/g, '') !== CUSTOMER_ID) return {status: 'refused', error: 'queued for another account'};
  if (String(row[4] || '').trim().length < 2) return {status: 'refused', error: 'no approval text'};
  if (now - Number(row[2] || 0) > QUEUE_MAX_AGE_SECONDS) return {status: 'expired', error: 'approved more than 3 hours before this run'};
  let items;
  let ceiling;
  let purses;
  try {
    const payload = JSON.parse(payloadText);
    items = payload.items;
    ceiling = payload.ceiling_micros;
    purses = payload.purses;
  } catch (e) {
    return {status: 'refused', error: 'unreadable payload'};
  }
  if (!items || !items.length) return {status: 'refused', error: 'empty payload'};
  const bad = guard(items);
  if (bad) return {status: 'refused', error: bad};
  for (let i = 0; i < items.length; i++) {
    const c = items[i].check;
    if (!c) continue;
    const want = c.before_raw !== undefined && c.before_raw !== null ? String(c.before_raw) : String(items[i].before);
    const live = readCheck(c, '0');
    if (live !== want) {
      return {status: 'state_changed', error: items[i].what + ' ' + items[i].field + ' is now ' + live + ', not ' + items[i].before + ' as previewed. Nothing applied.'};
    }
  }
  const money = items.some(it => it.ops.some(o => o.campaignBudgetOperation || o.campaignOperation)) ? moneyCheck(items, ceiling, purses) : '';
  if (money) return {status: 'refused', error: money + '. Nothing applied.'};
  const ops = [];
  items.forEach(it => it.ops.forEach(o => ops.push(o)));
  if (!preview && !claim()) return {status: 'taken'};
  let res;
  const errors = [];
  try {
    res = AdsApp.mutateAll(ops, {partialFailure: false});
    res.forEach((r, i) => {
      if (!r.isSuccessful()) errors.push('#' + (i + 1) + ' ' + Object.keys(ops[i])[0] + ': ' + r.getErrorMessages().join('; '));
    });
  } catch (e) {
    return {status: preview ? 'preview_failed' : 'unknown', error: 'Google was called and the answer was lost: ' + msg(e)};
  }
  if (errors.length) return {status: preview ? 'preview_failed' : 'failed', error: errors.join(' | ').slice(0, 3000)};
  if (preview) return {status: 'preview_ok', error: ''};
  const out = [];
  let k = 0;
  items.forEach(it => {
    const mine = res.slice(k, k + it.ops.length);
    k += it.ops.length;
    if (it.check) {
      try {
        const live = readCheck(it.check, 'undefined');
        out.push(live === String(it.check.expect) ? 'verified' : 'FAILED (reads ' + live + ')');
      } catch (e) {
        out.push('applied, not read back (' + msg(e).slice(0, 80) + ')');
      }
    } else {
      let names = [];
      try {
        names = mine.map(r => String(r.getResourceName() || ''));
      } catch (e) {
        names = [];
      }
      out.push(names.length && names.every(n => n) ? 'created ' + names[names.length - 1].split('/').pop() : 'unknown (no resource name returned)');
    }
  });
  return {status: 'done', error: '', items: out};
}

function runQueue(ss, now, preview) {
  const sh = tab(ss, 'queue');
  const rows = body(sh);
  const waiting = [];
  rows.forEach((r, i) => {
    if (String(r[3]) === 'approved' && r[0]) waiting.push(i);
  });
  if (!waiting.length) return 'empty';
  const parts = {};
  body(tab(ss, 'payloads')).forEach(p => {
    const id = String(p[0]);
    (parts[id] = parts[id] || [])[Number(p[1]) - 1] = p[3];
  });
  let done = 0;
  const twin = (all, i) => all.some((r, j) => j !== i && String(r[0]) === String(all[i][0]) &&
    (String(r[3]) === 'approved' ? j < i : String(r[3]) !== 'duplicate'));
  waiting.forEach(i => {
    const id = String(rows[i][0]);
    if (twin(rows, i)) {
      if (!preview) sh.getRange(i + 2, 4).setValue('duplicate');
      return;
    }
    let res;
    const claim = () => {
      const cell = sh.getRange(i + 2, 4);
      if (String(cell.getValue()) !== 'approved' || twin(body(sh), i)) return false;
      cell.setValue('running');
      SpreadsheetApp.flush();
      return true;
    };
    try {
      res = processItem(rows[i], parts[id] ? join(parts[id]) : '', now, preview, claim);
      if (res.status === 'taken') return;
    } catch (e) {
      res = {status: preview ? 'preview_failed' : 'not_started', error: msg(e)};
    }
    const cell = 'J:' + JSON.stringify(res).slice(0, 45000);
    if (preview) {
      sh.getRange(i + 2, 10).setValue(cell);
    } else {
      sh.getRange(i + 2, 8).setValue(now);
      sh.getRange(i + 2, 9).setValue(cell);
      sh.getRange(i + 2, 4).setValue(res.status);
      done++;
    }
  });
  return (preview ? 'previewed ' : 'handled ') + waiting.length;
}
