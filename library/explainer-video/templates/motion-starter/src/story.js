// The film's content. For a new film, edit this file only; main.js is the engine (touch it only to add new moves).
// Default template: the example below is the Hermes Agent film (2026-10-08); replace every value with yours.
// Every `line` must be a line id in the voice timing (<project>/voiceover/timing.json, read automatically; see vite.config.js).
// Text fields accept a little HTML (<b>, <br>); {n} = number of helpers. Headline: "/" new line, *word = accent colour, @ = logo slot.
export default {
  theme: { bg: "#F5F4F0", ink: "#0E0E10", muted: "#6B6B73", line: "#E6E4DE", accent: "#F5A524", accentInk: "#E08A00" },
  hero: { color: "#121214", wings: true },            // the brand mascot (black blob, accent wings)

  // 3-6 helpers. item: check | lens | clock | book | star | bolt | chat | chart (the prop the mascot holds)
  helpers: [
    { id: "planner", name: "The Planner", short: "Planner", ds: "Turns your goal into weekly milestones", color: "#6D5BFF", item: "check" },
    { id: "research", name: "The Researcher", short: "Researcher", ds: "Reads the web and sums it up", color: "#14B8A6", item: "lens" },
    { id: "schedule", name: "The Scheduler", short: "Scheduler", ds: "Daily check-ins, on a schedule", color: "#FF7A1A", item: "clock" },
    { id: "memory", name: "The Memory", short: "Memory", ds: "Remembers what you decide", color: "#F43F7E", item: "book" },
    { id: "skills", name: "The Skill Builder", short: "Skill Builder", ds: "Turns routines into reusable skills", color: "#22C55E", item: "star" },
  ],

  hook: { line: "v1", headline: "How to hit any goal / with @*Hermes *Agent" },
  tunnelWords: ["goals", "habits", "research", "reminders", "memory", "skills", "Telegram", "milestones"],
  prompt: { line: "v2", text: "@hermes help me launch my podcast by December", mention: "@hermes", placeholder: "Message Hermes" },
  reply: {
    line: "v3", text: "On it. I'm building you a goal team of {n} helpers.",
    status: ["<b>Connected</b> to Telegram", "<b>Memory</b> on · goal saved"], working: "Creating {n} helpers…",
  },
  list: { line: "v4", search: "Search helpers", badge: "● Ready" },
  recap: { title: "Your goal team", sub: "{n} helpers" },
  app: {
    head: "🎯 Goal: launch my podcast", headSub: "· 12 weeks · 6 members",
    thread: "Goal: launch my podcast", threadSub: "Hermes + {n} helpers", compose: "Message the team",
  },

  // One card per helper, in narration order. kind: plan | stack | toggles | chips | code (fields: references/motion-graphics.md in the skill).
  cards: [
    { helper: "planner", line: "v5", say: "I mapped your goal into a 12-week plan.", kind: "plan",
      title: "Launch my podcast", badge: "Week 3 of 12", progress: 0.25,
      rows: [["Week 1", "Pick the niche and the name", "Done"], ["Week 2", "Record a pilot episode", "Done"], ["Week 3", "Book 5 guests", "In progress"],
        ["Week 6", "Record episodes 1–3", "Planned"], ["Week 8", "Launch on Spotify", "Planned"], ["Week 12", "Reach 1,000 listens", "Goal"]] },
    { helper: "research", line: "v6", say: "I read 14 sources. Here's what works.", kind: "stack",
      pages: [["#FDE68A", "#F59E0B", "Podcast launch checklist"], ["#A7F3D0", "#10B981", "Best episode length"], ["#C7D2FE", "#6366F1", "Interview format guide"],
        ["#FBCFE8", "#EC4899", "Mic setup under $100"], ["#BAE6FD", "#0EA5E9", "Growing your first 1,000"], ["#FED7AA", "#F97316", "Guest outreach scripts"]],
      chips: ["Top format: <b>25-min interviews</b>", "Best day to publish: <b>Tuesday</b>"] },
    { helper: "schedule", line: "v7", say: "Your check-ins are scheduled.", kind: "toggles",
      title: "Cron jobs", badge: "→ Telegram",
      rows: [["Daily · 08:00", "Morning check-in: today's 3 tasks"], ["Fridays · 17:00", "Weekly review of the plan"], ["1st of month", "Progress report vs. goal"]],
      toast: { from: "TELEGRAM · HERMES · 08:00", text: "Good morning! Today: record the intro, email 2 guests, pick the cover art." } },
    { helper: "memory", line: "v8", say: "Saved to memory.", kind: "chips",
      chips: ["You record on <b>Sundays</b>", "Prefers <b>25-min</b> episodes", "Guest list: <b>12 names</b>", "Decided: <b>Spotify first</b>", "Liked: <b>cold-open hooks</b>", "Skip: Monday releases"] },
    { helper: "skills", line: "v9", say: "New skill saved: <b>episode-outline</b>", kind: "code",
      code: ["<span class='c'>skill</span> episode-outline", "<span class='d'># built from your last 3 episodes</span>", "1. Pull the guest's bio and recent posts",
        "2. Draft 5 questions, hardest last", "3. Write a 20-second cold-open hook", "4. Send the outline to Telegram"],
      counter: { from: 1, to: 4, label: "Used {n}× · improves each time" } },
  ],

  finale: { line: "v10", title: "Your goals.<br>On autopilot.", sub: "with Hermes Agent" },
  end: { line: "v11", brand: "Hermes Agent", button: "Comment <b>HERMES</b> to get my setup",
    fine: "Open-source agent by Nous Research · not affiliated · UI shown is illustrative" },
  pill: "Comment <b>HERMES</b> to get my setup",   // persistent CTA; "" hides it
  captions: true,                                    // spoken words drawn in-page (then vo_mix "captions": "none")
};
