export const meta = {
  name: 'idea-council',
  description: 'Idea Council: scouts collect public evidence, miners tag it, ideators propose SaaS ideas, a council debates in rounds, the chair decides',
  whenToUse: 'Run by the idea-council skill with args { runDir, skillDir, brief, maxRounds, scoutTarget }',
  phases: [
    { title: 'Scout', detail: 'one scout per free source family fills the evidence store' },
    { title: 'Mine', detail: 'miners tag every item; the analyst ranks pains' },
    { title: 'Ideas', detail: 'three ideators with different lenses' },
    { title: 'Council', detail: 'debate rounds: six roles, chair cuts, scouts fetch missing evidence' },
    { title: 'Decide', detail: 'decision memo, validation plan, MVP brief' },
  ],
}

const A = args || {}
if (!A.runDir || !A.skillDir || !A.brief) throw new Error('args need runDir, skillDir and brief')
const RUN = A.runDir, S = `${A.skillDir}/scripts`, ROUNDS = A.maxRounds || 3, TARGET = A.scoutTarget || 200
const EV = `node "${S}/evidence.mjs"`, COL = `node "${S}/collect.mjs"`
const BRIEF = `FOUNDER BRIEF (fit filter):\n${A.brief}`
const RULES = `RULES: public data only; never log in, never bypass a block or CAPTCHA (a blocked page is skipped).
Every pain, quote, number, price and competitor you state must cite evidence ids (E-...) from the store or a URL you
actually read; label anything else INFERRED. Simulated customer opinions are never evidence. Be concise.`
const TOOLS = `TOOLS (run with your shell, from any folder):
- ${COL} hn "${RUN}" '"exact phrase"' [--pages 2] [--tags comment|story] --writer <you>   (Hacker News, last 2 years)
- ${COL} appstore "${RUN}" "<app category term>" [--apps 5] [--pages 4] --writer <you>   (1-3 star App Store reviews)
- ${COL} se "${RUN}" "<query>" [--site softwarerecs|webapps|superuser|workplace|freelancing] --writer <you>   (Stack Exchange, 300 calls/day shared: few, broad queries)
- ${COL} gh "${RUN}" "<query>" [--limit 50] --writer <you>   (GitHub issues)
- ${COL} web "${RUN}" <url> --writer <you>   (any public page as chunks; blocked pages are skipped)
- ${EV} add "${RUN}" <you> <items.json>   (your own items from WebSearch/WebFetch: [{source,url,title,text,date}] with the real URL and the real snippet text)
- ${EV} stats "${RUN}" | ${EV} search "${RUN}" "<regex>" [--limit 40] | ${EV} get "${RUN}" <ids> | ${EV} pains "${RUN}"`

const SCOUTS = [
  { key: 'hn', job: 'Hacker News comments where people describe a costly problem, a manual workaround, paying for something clumsy, or "I would pay for". Use 10-15 exact-phrase queries ("I would pay for", "we still use spreadsheets", "is there a tool that", "we hacked together", "biggest pain", "switched from", "too expensive for", "wish there was"), plus queries on business functions (scheduling, invoicing, compliance, reporting, onboarding, inventory, client portals).' },
  { key: 'appstore', job: 'App Store 1-3 star reviews of the most-rated business apps for small companies: 12-18 category terms (appointment booking, invoicing, field service, restaurant POS, gym management, salon booking, property management, inventory, CRM, team scheduling, tour booking, school management, clinic, construction, photography business, social media scheduler...). Reviews of paid tools show spend and switching.' },
  { key: 'softwarerecs', job: 'Stack Exchange "looking for software that..." requests (softwarerecs, webapps, freelancing, workplace): explicit needs with constraints. Max 12 calls total (shared daily quota).' },
  { key: 'github', job: 'GitHub issues with willingness to pay or strong feature demand on business/productivity tools ("would pay", "willing to pay", "paid plan", "enterprise feature", "workaround", "+1 we need"), 10-15 queries.' },
  { key: 'reddit', job: 'Reddit via WebSearch (site:reddit.com) for small-business and freelancer pain: "what software do you use for", "is there an app that", "I hate [tool]", "alternative to [tool]", "how do you manage" in r/smallbusiness, r/Entrepreneur, r/freelance, r/agency, r/sweatystartup, r/restaurateur, r/msp, r/realtors, r/Bookkeeping... Save each result as an item with the thread URL and the search snippet text (source "reddit-search"). Reddit blocks direct reading: do not try to bypass it. 25-40 searches.' },
  { key: 'money', job: 'Money signals: Upwork/Fiverr/freelancer gigs and job posts for recurring manual work (data entry, report building, lead lists, scheduling, bookkeeping clean-up), Indie Hackers and Product Hunt posts about tools people pay for, small-SaaS revenue posts, and G2/Capterra/Trustpilot pages when readable. Use WebSearch, then collect.mjs web on readable public pages. Source names like "upwork-search", "indiehackers", "producthunt", "trustpilot".' },
]
const ROLES = [
  { key: 'skeptic', brief: 'SKEPTIC. Try to kill each idea: counter-evidence, dead or crowded markets, failed startups, weak or cherry-picked evidence, tiny buyers. Default to kill when evidence is thin. Search for "[idea] failed", "shut down", competitor saturation.' },
  { key: 'competitors', brief: 'COMPETITOR ANALYST. For each idea, name the real competitors (with URLs you read), their price, what their 1-3 star reviews complain about (evidence ids), and the gap left. Score = size of the real gap.' },
  { key: 'market', brief: 'MARKET SIZER. Bottom-up only: count of reachable buyers (cite a source for the count) x realistic price x reachable share in year one. Score = credible revenue potential for a solo founder. No top-down "$5B market" claims.' },
  { key: 'builder', brief: 'BUILDER. Can the founder ship a sellable MVP in 4-6 weeks with Next.js, Supabase and AI APIs? Name the hardest technical risk, integrations needed, data access problems, and running cost per customer. Score = feasibility.' },
  { key: 'distribution', brief: 'DISTRIBUTION STRATEGIST. Exactly where the first 10 paying customers come from (named communities, directories, marketplaces, outbound lists), the message, and the cost. Score = how cheaply and quickly the first 10 can be reached from Morocco without paid ads.' },
  { key: 'customer', brief: 'CUSTOMER VOICE. Argue only from saved quotes: does the evidence show real pain, spend, workarounds and switching for THIS buyer? Quote ids. Score = strength of buyer evidence. Never invent what customers "would" say.' },
]

const SCOUT_SCHEMA = { type: 'object', required: ['items_added', 'queries', 'notable'], properties: {
  items_added: { type: 'integer' }, queries: { type: 'array', items: { type: 'string' } },
  notable: { type: 'array', items: { type: 'object', required: ['pain', 'ids'], properties: { pain: { type: 'string' }, ids: { type: 'array', items: { type: 'string' } } } } },
  problems: { type: 'string' } } }
const CHUNKS_SCHEMA = { type: 'object', required: ['total', 'chunks'], properties: { total: { type: 'integer' }, chunks: { type: 'array', items: { type: 'array', items: { type: 'string' } } } } }
const MINER_SCHEMA = { type: 'object', required: ['tagged', 'clusters'], properties: { tagged: { type: 'integer' },
  clusters: { type: 'array', items: { type: 'object', required: ['pain', 'ids'], properties: { pain: { type: 'string' }, buyer: { type: 'string' }, ids: { type: 'array', items: { type: 'string' } }, spend: { type: 'integer' }, workaround: { type: 'integer' }, note: { type: 'string' } } } } } }
const PAINS_SCHEMA = { type: 'object', required: ['pains'], properties: { pains: { type: 'array', items: { type: 'object',
  required: ['id', 'pain', 'buyer', 'evidence_ids', 'independent_sources', 'score', 'why'],
  properties: { id: { type: 'string' }, pain: { type: 'string' }, buyer: { type: 'string' }, evidence_ids: { type: 'array', items: { type: 'string' } },
    independent_sources: { type: 'integer' }, spend_signals: { type: 'integer' }, workaround_signals: { type: 'integer' }, switch_signals: { type: 'integer' },
    score: { type: 'number' }, why: { type: 'string' } } } }, coverage_note: { type: 'string' } } }
const IDEAS_SCHEMA = { type: 'object', required: ['ideas'], properties: { ideas: { type: 'array', items: { type: 'object',
  required: ['name', 'one_liner', 'buyer', 'pains', 'wedge', 'price', 'why_now', 'mvp', 'evidence_ids'],
  properties: { name: { type: 'string' }, one_liner: { type: 'string' }, buyer: { type: 'string' }, pains: { type: 'array', items: { type: 'string' } },
    wedge: { type: 'string' }, price: { type: 'string' }, why_now: { type: 'string' }, mvp: { type: 'array', items: { type: 'string' } }, evidence_ids: { type: 'array', items: { type: 'string' } } } } } } }
const POST_SCHEMA = { type: 'object', required: ['posts'], properties: { posts: { type: 'array', items: { type: 'object',
  required: ['idea', 'score', 'verdict', 'argument', 'evidence'],
  properties: { idea: { type: 'string' }, score: { type: 'number' }, verdict: { type: 'string', enum: ['keep', 'kill', 'unsure'] },
    argument: { type: 'string' }, evidence: { type: 'array', items: { type: 'string' } }, kill_argument: { type: 'string' }, evidence_request: { type: 'string' } } } } } }
const CHAIR_SCHEMA = { type: 'object', required: ['summary', 'ranking', 'evidence_requests', 'stop', 'stop_reason'], properties: {
  summary: { type: 'string' },
  ranking: { type: 'array', items: { type: 'object', required: ['idea', 'total', 'keep', 'reason'], properties: { idea: { type: 'string' }, total: { type: 'number' }, keep: { type: 'boolean' }, reason: { type: 'string' }, open_kill_arguments: { type: 'array', items: { type: 'string' } } } } },
  evidence_requests: { type: 'array', items: { type: 'object', required: ['idea', 'question'], properties: { idea: { type: 'string' }, question: { type: 'string' }, how: { type: 'string' } } } },
  stop: { type: 'boolean' }, stop_reason: { type: 'string' } } }
const FETCH_SCHEMA = { type: 'object', required: ['answer', 'supports', 'evidence'], properties: { answer: { type: 'string' }, supports: { type: 'string', enum: ['supports', 'refutes', 'mixed', 'not found'] }, evidence: { type: 'array', items: { type: 'string' } } } }
const MEMO_SCHEMA = { type: 'object', required: ['recommended', 'runners_up', 'validation_plan', 'mvp_brief', 'what_would_change_our_mind'], properties: {
  recommended: { type: 'object', required: ['name', 'one_liner', 'buyer', 'price', 'score_breakdown', 'top_quotes', 'competitors', 'market_size', 'first_10_customers', 'kill_risks'], properties: {
    name: { type: 'string' }, one_liner: { type: 'string' }, buyer: { type: 'string' }, price: { type: 'string' }, score_breakdown: { type: 'string' },
    top_quotes: { type: 'array', items: { type: 'object', required: ['id', 'quote', 'url'], properties: { id: { type: 'string' }, quote: { type: 'string' }, url: { type: 'string' } } } },
    competitors: { type: 'array', items: { type: 'object', required: ['name', 'price', 'gap'], properties: { name: { type: 'string' }, url: { type: 'string' }, price: { type: 'string' }, gap: { type: 'string' } } } },
    market_size: { type: 'string' }, first_10_customers: { type: 'string' }, kill_risks: { type: 'array', items: { type: 'string' } } } },
  runners_up: { type: 'array', items: { type: 'object', required: ['name', 'one_liner', 'why_not_first'], properties: { name: { type: 'string' }, one_liner: { type: 'string' }, why_not_first: { type: 'string' } } } },
  validation_plan: { type: 'object', required: ['landing_headline', 'where_to_post', 'interview_questions', 'success_threshold', 'kill_threshold'], properties: {
    landing_headline: { type: 'string' }, landing_subhead: { type: 'string' }, where_to_post: { type: 'array', items: { type: 'string' } },
    interview_questions: { type: 'array', items: { type: 'string' } }, success_threshold: { type: 'string' }, kill_threshold: { type: 'string' } } },
  mvp_brief: { type: 'object', required: ['features', 'pages', 'data_model', 'pricing', 'build_weeks'], properties: {
    features: { type: 'array', items: { type: 'string' } }, pages: { type: 'array', items: { type: 'string' } }, data_model: { type: 'array', items: { type: 'string' } },
    integrations: { type: 'array', items: { type: 'string' } }, pricing: { type: 'string' }, build_weeks: { type: 'string' } } },
  what_would_change_our_mind: { type: 'array', items: { type: 'string' } } } }

// ---------- 1. Scout ----------
phase('Scout')
log(`Scouting ${SCOUTS.length} source families, about ${TARGET} items each, into ${RUN}`)
const scouts = await parallel(SCOUTS.map((s) => () => agent(
  `You are the "${s.key}" SCOUT of an Idea Council looking for a SaaS idea worth building.\n${BRIEF}\n\nYOUR SOURCE: ${s.job}\n\n${TOOLS}\nUse writer name "${s.key}" for everything you add.\n` +
  `Collect about ${TARGET} relevant items (stop near the target; quality over volume: skip pure opinion and off-topic chatter when you add your own items). ` +
  `Vary queries across many industries and business functions; don't fixate on one niche. Then run "${EV} search" on your own items to spot the strongest pains.\n${RULES}\n` +
  `Return: items_added (from the tools' output), the queries you used, up to 8 notable pains each with 2-5 evidence ids, and any problems (blocked sites, quotas).`,
  { label: `scout:${s.key}`, phase: 'Scout', schema: SCOUT_SCHEMA, effort: 'medium' })))
const scoutOk = scouts.filter(Boolean)
log(`Scouts done: ${scoutOk.reduce((n, s) => n + (s.items_added || 0), 0)} items reported by ${scoutOk.length}/${SCOUTS.length} scouts`)

// ---------- 2. Mine ----------
phase('Mine')
const clerk = await agent(`Run: ${EV} stats "${RUN}" and then ${EV} chunks "${RUN}" 120 . Return total = number of items in the store and chunks = the JSON array printed by the chunks command, exactly.`,
  { label: 'clerk:chunks', phase: 'Mine', schema: CHUNKS_SCHEMA, effort: 'low' })
const chunks = (clerk?.chunks || []).filter((c) => c.length)
log(`Mining ${clerk?.total || 0} items in ${chunks.length} chunks`)
const mined = await pipeline(chunks, (ids, _o, i) => agent(
  `You are MINER ${i + 1} of an Idea Council. Read these evidence items: ${EV} dump "${RUN}" ${ids.join(',')} --chars 600\n` +
  `For EVERY item decide: pain (a short, reusable label naming the job and the problem, e.g. "salon owners: no-shows and manual reminders"; use "none" for off-topic, praise or chatter), ` +
  `signals (any of spend, workaround, switch, request, complaint), buyer (who would pay), intensity 1-5. Reuse the same label for the same pain so counts add up.\n` +
  `Write all tags to a JSON file [{id,pain,signals,buyer,intensity}] and run: ${EV} tag "${RUN}" miner${i + 1} <file>\n` +
  `Return tagged (count) and the clusters you saw (pain, buyer, ids, spend and workaround counts, a one-line note). ${RULES}`,
  { label: `miner:${i + 1}`, phase: 'Mine', schema: MINER_SCHEMA, effort: 'low' }))
const minerClusters = mined.filter(Boolean).flatMap((m) => m.clusters || [])
log(`Miners tagged ${mined.filter(Boolean).reduce((n, m) => n + (m.tagged || 0), 0)} items into ${minerClusters.length} raw clusters`)
const pains = await agent(
  `You are the ANALYST of an Idea Council. Merge the miners' clusters into the TOP 15 PAINS worth a SaaS.\n${BRIEF}\n\n` +
  `Raw clusters (from ${mined.filter(Boolean).length} miners):\n${JSON.stringify(minerClusters).slice(0, 60000)}\n\n` +
  `Also run ${EV} pains "${RUN}" --limit 60 for store-wide counts, and ${EV} get / search to read the strongest items.\n` +
  `Score each pain 0-100: spend signals and workarounds weigh most, then switching, independent sources (different sites/authors; one thread counts once), intensity, identifiable buyer, then frequency. ` +
  `Popularity and viral threads count little. Need at least 3 independent sources to rank in the top 10; otherwise say so in "why". IDs P1..P15. Add a coverage_note on what the store lacks.\n${RULES}`,
  { label: 'analyst', phase: 'Mine', schema: PAINS_SCHEMA })
const PAINS = pains?.pains || []
log(`Analyst ranked ${PAINS.length} pains; top: ${PAINS.slice(0, 3).map((p) => p.pain).join(' | ')}`)

// ---------- 3. Ideas ----------
phase('Ideas')
const LENSES = [
  'PAIN-FIRST: the sharpest, most-evidenced pains; the smallest product that removes them.',
  'MONEY-FIRST: where people already spend (tools, freelancers, staff hours); a cheaper or automated replacement.',
  'FOUNDER-FIT AND AI-LEVERAGE: what this founder can build and sell fastest, where new AI capability makes an old pain newly solvable.',
]
const ideaSets = await parallel(LENSES.map((lens, i) => () => agent(
  `You are IDEATOR ${i + 1} (${lens.split(':')[0]}) of an Idea Council.\n${BRIEF}\n\nLENS: ${lens}\n\nTOP PAINS:\n${JSON.stringify(PAINS)}\n\n` +
  `Propose 6 SaaS ideas. Each: name, one_liner, buyer, pains (P ids), wedge (why someone switches), price (monthly, with reasoning), why_now, mvp (3-6 features), evidence_ids. ` +
  `You may use ${EV} search/get to check evidence. No idea without evidence ids.\n${RULES}`,
  { label: `ideator:${i + 1}`, phase: 'Ideas', schema: IDEAS_SCHEMA })))
const seenNames = new Set()
let IDEAS = ideaSets.filter(Boolean).flatMap((s) => s.ideas || []).filter((x) => { const k = x.name.toLowerCase().replace(/[^a-z0-9]/g, ''); if (seenNames.has(k)) return false; seenNames.add(k); return true })
log(`${IDEAS.length} candidate ideas`)

// ---------- 4. Council ----------
phase('Council')
const board = []          // { round, chair summary, ranking, findings }
let stopReason = `reached the round limit (${ROUNDS})`, lastRanking = []
for (let r = 1; r <= ROUNDS; r++) {
  const keepN = r === 1 ? 8 : r === 2 ? 4 : 3
  const history = board.map((b) => `ROUND ${b.round} CHAIR: ${b.summary}\nRanking: ${b.ranking.map((x) => `${x.idea} ${x.total}${x.keep ? '' : ' (cut)'}`).join('; ')}\nNew evidence: ${b.findings.map((f) => `[${f.idea}] ${f.question} -> ${f.supports}: ${f.answer} (${(f.evidence || []).join(',')})`).join(' | ')}`).join('\n\n')
  const posts = await parallel(ROLES.map((role) => () => agent(
    `You are the ${role.brief}\nThis is round ${r} of an Idea Council debate.\n${BRIEF}\n\nIDEAS ON THE TABLE:\n${JSON.stringify(IDEAS)}\n\nTOP PAINS:\n${JSON.stringify(PAINS.map((p) => ({ id: p.id, pain: p.pain, buyer: p.buyer, score: p.score })))}\n\n` +
    (history ? `THE BOARD SO FAR (read it; answer the other roles' open points, don't repeat yourself):\n${history}\n\n` : '') +
    `${TOOLS}\nPost one entry per idea: score 0-10 on YOUR dimension only, verdict keep/kill/unsure, a short argument, evidence (ids or URLs you read), a kill_argument if you have one, and an evidence_request if a fact would change your vote.\n${RULES}`,
    { label: `r${r}:${role.key}`, phase: 'Council', schema: POST_SCHEMA })))
  const roundPosts = ROLES.map((role, i) => ({ role: role.key, posts: posts[i]?.posts || [] }))
  const chair = await agent(
    `You are the CHAIR of an Idea Council, closing round ${r} of at most ${ROUNDS}.\n${BRIEF}\n\nIDEAS:\n${JSON.stringify(IDEAS.map((x) => ({ name: x.name, one_liner: x.one_liner, buyer: x.buyer, price: x.price })))}\n\n` +
    (history ? `EARLIER ROUNDS:\n${history}\n\n` : '') + `THIS ROUND'S POSTS (six roles):\n${JSON.stringify(roundPosts).slice(0, 90000)}\n\n` +
    `Do: 1) summarise agreements and disagreements in plain words; 2) total score per idea (sum of role scores, then adjust down for unanswered kill arguments; say why); ` +
    `3) keep the top ${keepN} (keep:true), cut the rest with a reason; 4) list at most 3 evidence_requests that would most change the ranking (idea, question, how to check with the tools); ` +
    `5) stop = true only if the top idea had NO new kill argument this round and its lead is clear, or this is round ${ROUNDS}. Give stop_reason.\n${RULES}`,
    { label: `r${r}:chair`, phase: 'Council', schema: CHAIR_SCHEMA })
  if (!chair) { stopReason = `chair failed in round ${r}`; break }
  lastRanking = chair.ranking
  const findings = (r < ROUNDS && !chair.stop) ? (await pipeline(chair.evidence_requests.slice(0, 3), (q, _o, i) => agent(
    `You are an EVIDENCE SCOUT answering one question for the Idea Council.\nIdea: ${q.idea}\nQuestion: ${q.question}\nSuggested approach: ${q.how || 'your choice'}\n\n${TOOLS}\nUse writer name "r${r}q${i + 1}" for items you add.\n` +
    `Find real evidence for or against. Return a short answer, whether it supports or refutes the idea, and the evidence ids/URLs.\n${RULES}`,
    { label: `r${r}:fetch${i + 1}`, phase: 'Council', schema: FETCH_SCHEMA, effort: 'medium' }).then((f) => f && { ...f, idea: q.idea, question: q.question }))).filter(Boolean) : []
  board.push({ round: r, summary: chair.summary, ranking: chair.ranking, posts: roundPosts, findings })
  const norm = (s) => (s || '').toLowerCase().replace(/[^a-z0-9]/g, '')
  const keep = chair.ranking.filter((x) => x.keep).map((x) => norm(x.idea))
  const before = IDEAS.length
  const kept = IDEAS.filter((x) => keep.some((k) => k && (norm(x.name) === k || norm(x.name).includes(k) || k.includes(norm(x.name)))))
  if (kept.length) IDEAS = kept
  else log(`Round ${r}: chair's kept names didn't match idea names; keeping all ${before} ideas for the next round`)
  log(`Round ${r}: kept ${IDEAS.length}/${before}; leader ${chair.ranking[0]?.idea} (${chair.ranking[0]?.total}); ${chair.stop ? 'STOP: ' + chair.stop_reason : findings.length + ' evidence requests answered'}`)
  if (chair.stop) { stopReason = chair.stop_reason; break }
}

// ---------- 5. Decide ----------
phase('Decide')
const memo = await agent(
  `You are the CHAIR writing the Idea Council's decision memo.\n${BRIEF}\n\nFINAL IDEAS:\n${JSON.stringify(IDEAS)}\n\nFINAL RANKING:\n${JSON.stringify(lastRanking)}\n\n` +
  `DEBATE (chair summaries and new evidence):\n${board.map((b) => `R${b.round}: ${b.summary}\n${b.findings.map((f) => `${f.idea}: ${f.question} -> ${f.supports}: ${f.answer}`).join('\n')}`).join('\n\n')}\n\n` +
  `${TOOLS}\nUse ${EV} get to pull the exact text and URL of the quotes you cite (top_quotes: 5 strongest, verbatim, with id and url). ` +
  `Write: the recommended idea (with competitors and prices you can source, bottom-up market size, how the first 10 customers are reached, kill risks), two runners-up with why they're not first, ` +
  `a 7-day validation plan (landing headline/subhead, where to post, 8-10 interview questions, success and kill thresholds), an MVP brief (features, pages, data model, integrations, pricing, build weeks), ` +
  `and what would change our mind. Plain words, no hype.\n${RULES}`,
  { label: 'chair:memo', phase: 'Decide', schema: MEMO_SCHEMA })

return { stop_reason: stopReason, scouts: SCOUTS.map((s, i) => ({ key: s.key, ...(scouts[i] || { failed: true }) })), pains: PAINS, coverage_note: pains?.coverage_note,
  ideas_initial: ideaSets.filter(Boolean).flatMap((s) => s.ideas || []), board, final_ideas: IDEAS, memo }
