export const meta = {
  name: 'viral-patterns-run',
  description: 'Research outlier posts in a niche, reverse-engineer them, generate original ideas and a QA-checked script + captions for one client',
  phases: [
    { title: 'Research', detail: 'one browser researcher per platform, sequential; platform notes in parallel' },
    { title: 'Reverse-engineer', detail: 'Pattern Cards for the top rows' },
    { title: 'Create', detail: 'idea sheets, script, captions' },
    { title: 'QA', detail: 'originality, facts, client gates' },
  ],
}
// args: { client: "clinic-a", niche: "clinic", platforms: ["facebook","instagram"], jobDir: "<project>/viral/clinic-a/2026-10-20-intake",
//         factsFile: "<project>/facts.md", skill: "~/.claude/skills/viral-patterns", date: "2026-10-20" }
// Copy this file into the session's folder before running (the Workflow tool refuses paths outside it).
const A = args || {}
const need = ['client', 'niche', 'platforms', 'jobDir', 'factsFile', 'skill', 'date']
for (const k of need) if (A[k] == null) throw new Error(`args.${k} is required (${need.join(', ')})`)
const S = A.skill
const common = `Skill: ${S}/SKILL.md (rules at the top hold). Job folder: ${A.jobDir}. Client: ${A.client}, niche value "${A.niche}", date ${A.date}. Client facts: ${A.factsFile}. Never invent a number: unknown = "[needs: who]". Return a short plain-text summary; write your handoff file as the board says (${S}/references/agents.md).`

phase('Research')
// browser work is sequential (one agent on the browser at a time); platform notes can run alongside
const notes = parallel(A.platforms.map((p) => () => agent(
  `${common} You are the Platform Algorithm agent for ${p}. Read ${S}/playbooks/${p}.md. Using WebSearch/WebFetch on OFFICIAL sources only (newsrooms, help centres, the X repo), check whether anything in its "Ranking signals" and "What not to do" changed since the file's research date. Write ${A.jobDir}/02-platform-notes-${p}.md: changed / unchanged / UNCONFIRMED with URLs. No browser.`,
  { label: `platform:${p}`, phase: 'Research' })))
const research = []
for (const p of A.platforms) {
  research.push(await agent(
    `${common} You are the Viral Researcher for ${p}. Read ${S}/playbooks/${p}.md ("Search queries" for niche "${A.niche}") and run "node ${S}/scripts/log.mjs fields". Load Claude in Chrome with ONE ToolSearch call (select:mcp__claude-in-chrome__tabs_context_mcp,mcp__claude-in-chrome__tabs_create_mcp,mcp__claude-in-chrome__navigate,mcp__claude-in-chrome__get_page_text,mcp__claude-in-chrome__find,mcp__claude-in-chrome__read_page,mcp__claude-in-chrome__computer,mcp__claude-in-chrome__browser_batch,mcp__claude-in-chrome__tabs_close_mcp), open one new tab, work read-only (no likes/follows/comments/DMs/downloads, never a password field; a login wall or CAPTCHA ends the task), close the tab at the end. Log 8+ outlier posts from the last 12 months with the numbers shown: write rows to ${A.jobDir}/rows-${p}.json and run "node ${S}/scripts/log.mjs add ${A.jobDir}/rows-${p}.json"; fix rejected rows. Append what worked and what hit walls to ${A.jobDir}/01-research.md.`,
    { label: `research:${p}`, phase: 'Research' }))
}
await notes
log(`research done for ${A.platforms.join(', ')}`)

phase('Reverse-engineer')
const cards = await agent(
  `${common} You are the Reverse-Engineering agent. Run "node ${S}/scripts/log.mjs top --niche ${A.niche} --n 5" and for the top 3 rows run "node ${S}/scripts/log.mjs card <id>", then open each card and write its Transfer section by hand (mechanism, what must change, what not to copy), using ${S}/references/evidence.md to name the hook type and structure and how strong the evidence is. Return the three card paths and one line per mechanism.`,
  { label: 'cards', phase: 'Reverse-engineer', schema: { type: 'object', properties: { cards: { type: 'array', items: { type: 'object', properties: { path: { type: 'string' }, mechanism: { type: 'string' } }, required: ['path', 'mechanism'] } } }, required: ['cards'] } })
if (!cards?.cards?.length) throw new Error('no Pattern Cards were produced: check the log has rows for this niche')

phase('Create')
const ideas = await parallel(cards.cards.map((c, i) => () => agent(
  `${common} You are the Creative Ideation agent. Pattern Card: ${c.path}. Fill ${S}/templates/idea-sheet.md as ${A.jobDir}/03-ideas-${i + 1}.md: 10 variations for this client, each changing at least 4 of angle/story/setting/characters/proof/format/value; proof = a fact from the facts file with its source or "[needs: …]". Pick 3 with reasons. Return the 3 picks in one line each.`,
  { label: `ideas:${i + 1}`, phase: 'Create' })))
const script = await agent(
  `${common} You are the Script/Storyboard + Copywriting agent. Picks: ${ideas.filter(Boolean).join(' | ')}. Choose the single strongest pick for ${A.platforms[0]} (say why), fill ${S}/templates/script-storyboard.md as ${A.jobDir}/04-script.md (beats with meaning, length per ${S}/playbooks/${A.platforms[0]}.md), then ${A.jobDir}/05-captions.md with one caption block per platform in ${A.platforms.join(', ')} from ${S}/templates/hooks-captions-ctas.md. One CTA per post, a real deliverable. Return the hook line and the CTA.`,
  { label: 'script+captions', phase: 'Create' })

phase('QA')
const qa = await agent(
  `${common} You are the QA/Compliance agent. Inputs: ${A.jobDir}/04-script.md, ${A.jobDir}/05-captions.md, the source posts' text (fetch each Pattern Card's source URL text from the log row hook_text and your own reading of the card). Run "node ${S}/scripts/originality.mjs ${A.jobDir}/04-script.md <source texts saved as files in ${A.jobDir}/sources/>" and the same for the captions; check every number has a source or is "[needs: …]"; check the client gates in ${S}/SKILL.md and the platform "What not to do" in each playbook. Write ${A.jobDir}/06-qa.md with PASS/FAIL per item and the fixes you applied to 04/05. Return pass=true only if everything passes.`,
  { label: 'qa', phase: 'QA', schema: { type: 'object', properties: { pass: { type: 'boolean' }, blockers: { type: 'array', items: { type: 'string' } } }, required: ['pass', 'blockers'] } })
return { jobDir: A.jobDir, cards: cards.cards, script: script, qa }
