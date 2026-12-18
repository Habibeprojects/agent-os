// Template type: REFERENCE ONLY. Borrow its patterns (two accounts, seeding, cleanup, chapters);
// don't copy its story or data into another project. Start new specs from demo.spec.mjs.
// Worked example: the TaskPair onboarding walkthrough (two test accounts, seeded data, cleanup).
// Run from the TaskPair project root:
//   node ~/.claude/skills/app-demo-video/scripts/run.mjs ~/.claude/skills/app-demo-video/templates/example-app.spec.mjs
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";

const ENGINE = path.join(os.homedir(), ".claude/skills/app-demo-video/scripts/engine.mjs");
const { loadEnvFile, env } = await import(pathToFileURL(ENGINE).href);
loadEnvFile(".env.test.local");

const BASE = process.env.DEMO_URL ?? "https://taskpair.example.com";
const TZ = "Europe/London";
const dayKey = (offset) =>
  new Intl.DateTimeFormat("en-CA", { timeZone: TZ, year: "numeric", month: "2-digit", day: "2-digit" }).format(new Date(Date.now() + offset * 864e5));

const SEED = [
  { title: "Finalize pricing page copy", assignee: "Alex", due: dayKey(0), priority: "high" },
  { title: "Review signup analytics", assignee: "Sam", due: dayKey(1), priority: "medium" },
  { title: "Prepare the investor update", due: dayKey(3), priority: "high", shared: true },
];
const NEW_TASK = "Record the product demo video";
const NEW_NOTE = "Decision: launch on October 1st";

async function quickLogin(p, who) {
  await p.goto(BASE + "/login");
  await p.locator('input[type="email"]').fill(env(`TEST_${who}_EMAIL`));
  await p.locator('input[type="password"]').fill(env(`TEST_${who}_PASSWORD`));
  await p.locator('button[type="submit"]').click();
  await p.waitForURL("**/app**");
}
async function demoLogin(d, who) {
  await d.type('input[type="email"]', env(`TEST_${who}_EMAIL`));
  await d.type('input[type="password"]', env(`TEST_${who}_PASSWORD`));
  await d.click('button[type="submit"]');
  await d.page.waitForURL("**/app**");
  await d.page.waitForLoadState("networkidle");
}
const nav = (d, href) => d.navClick(`aside a[href="${href}"]`, href);
const tasksPosted = (d) => d.page.waitForResponse((r) => r.request().method() === "POST" && r.url().includes("/app/tasks"));

export default {
  baseUrl: BASE,
  goal: "onboarding",
  output: "scripts/demo-video/out/skill-example",
  fileName: "TaskPair-walkthrough.mp4",
  viewport: "desktop",
  browser: { timezoneId: TZ, locale: "en-GB" },
  voice: { engine: "edge", name: "en-US-AndrewMultilingualNeural", rate: "+4%" },
  subtitles: "soft",
  thumbnail: { scene: "dashboard", offset: 2 },
  gif: { scene: "create-task", seconds: 8 },

  async setup({ newContext }) {
    const ctx = await newContext();
    const p = await ctx.newPage();
    await quickLogin(p, "OWNER");
    await p.goto(BASE + "/app/tasks");
    for (const t of SEED) {
      await p.getByTestId("new-task-button").click();
      const dlg = p.getByTestId("new-task-dialog");
      await dlg.getByTestId("task-title-input").fill(t.title);
      if (t.assignee) {
        const v = await dlg.getByLabel("Assignee").locator("option", { hasText: t.assignee }).first().getAttribute("value");
        await dlg.getByLabel("Assignee").selectOption(v);
      }
      await dlg.getByLabel("Priority").selectOption(t.priority);
      await dlg.getByTestId("task-due-input").fill(t.due);
      if (t.shared) await dlg.getByRole("checkbox", { name: /Shared task/ }).check();
      await dlg.getByTestId("task-save-button").click();
      await dlg.waitFor({ state: "hidden" });
    }
    await ctx.close();
  },

  async cleanup({ newContext }) {
    const ctx = await newContext();
    const p = await ctx.newPage();
    await quickLogin(p, "OWNER");
    for (const title of [...SEED.map((t) => t.title), NEW_TASK]) {
      for (const tab of ["all", "completed"]) {
        await p.goto(BASE + "/app/tasks");
        await p.getByTestId(`tasks-tab-${tab}`).click();
        const row = p.getByTestId(`task-row-${title}`);
        while ((await row.count()) > 0) {
          await row.first().getByRole("button", { name: `Open task: ${title}` }).click();
          const panel = p.getByTestId("task-detail-panel");
          await panel.getByTestId("task-archive-button").click();
          await panel.getByTestId("task-archive-confirm").click();
          await panel.waitFor({ state: "hidden" });
        }
      }
    }
    await p.goto(BASE + "/app/notes");
    const note = p.getByTestId(`note-row-${NEW_NOTE}`);
    while ((await note.count()) > 0) {
      await note.first().click();
      await p.getByTestId("note-archive-button").click();
      await p.getByTestId("note-archive-confirm").click();
      await p.waitForTimeout(800);
    }
    await ctx.close();
  },

  async start(d) {
    await d.titleCard({ title: "TaskPair", subtitle: "A private workspace for two", ms: 1 });
  },

  scenes: [
    {
      id: "title",
      chapter: "Welcome",
      say: "Welcome to TaskPair: a private workspace where two people plan and get work done together.",
      run: async (d) => {
        await d.titleCard({ title: "TaskPair", subtitle: "A private workspace for two", ms: 3000 });
        await d.goto("/login");
      },
    },
    {
      id: "login",
      chapter: "Signing in",
      say: "There are no public sign-ups. The workspace owner creates each account, so only the two of you can get in. Let's sign in as Alex.",
      run: (d) => demoLogin(d, "OWNER"),
    },
    {
      id: "dashboard",
      chapter: "Today brief",
      say: "This is the Today brief: what's due today, what's overdue, what your partner assigned to you, and shared work. Every item has a Mark complete button. I'll finish the pricing page task.",
      run: async (d) => {
        await d.highlight('[data-testid="brief-due-today"]', 1300);
        await d.highlight('[data-testid="brief-overdue"]', 1300);
        await d.highlight('[data-testid="brief-assigned-by-others"]', 1300);
        await d.click(d.page.getByRole("button", { name: `Mark complete: ${SEED[0].title}` }).first());
      },
    },
    {
      id: "tasks",
      chapter: "Tasks",
      say: "The Tasks page groups work by due date. The tabs filter it: mine, my partner's, shared, unassigned, and completed.",
      run: async (d) => {
        await nav(d, "/app/tasks");
        await d.click(d.page.getByTestId("tasks-tab-mine"));
        await d.click(d.page.getByRole("tab", { name: /^Sam \(\d+\)$/ }));
        await d.click(d.page.getByTestId("tasks-tab-shared"));
        await d.click(d.page.getByTestId("tasks-tab-all"));
      },
    },
    {
      id: "create-task",
      chapter: "Creating a task",
      say: "To add a task, click New task and type a title. Then choose who it's for. I'll give this one to Sam, make it high priority, and set a due date for Saturday. Click Create task, and it's saved for both of you straight away.",
      run: async (d) => {
        await d.click(d.page.getByTestId("new-task-button"));
        const dlg = d.page.getByTestId("new-task-dialog");
        await d.type(dlg.getByTestId("task-title-input"), NEW_TASK);
        await d.choose(dlg.getByLabel("Assignee"), "Sam");
        await d.choose(dlg.getByLabel("Priority"), /high/i);
        await d.fill(dlg.getByTestId("task-due-input"), dayKey(2));
        await d.click(dlg.getByTestId("task-save-button"));
        await dlg.waitFor({ state: "hidden" });
      },
    },
    {
      id: "edit-task",
      chapter: "Editing a task",
      say: "Search finds any task by its title. Open it to change the status, description, assignee or due date. I'll move it to In progress and save. If you both edit the same task at once, the second save is refused rather than overwriting your partner's work.",
      run: async (d) => {
        await d.type(d.page.getByTestId("task-search"), "demo video");
        await d.click(d.page.getByRole("button", { name: `Open task: ${NEW_TASK}` }));
        const panel = d.page.getByTestId("task-detail-panel");
        await d.choose(panel.getByLabel("Status"), /progress/i);
        const saved = tasksPosted(d);
        await d.click(panel.getByTestId("task-save-button"));
        await saved;
        await d.click(panel.getByRole("button", { name: "Close task details" }));
        await d.page.getByTestId("task-search").fill("");
      },
    },
    {
      id: "notes",
      chapter: "Notes and decisions",
      say: "Notes hold everything that isn't a task: ideas, meeting notes, and decisions. Give the note a title, mark it as a decision so it appears in the weekly check-in, and pin it to keep it at the top.",
      run: async (d) => {
        await nav(d, "/app/notes");
        await d.click(d.page.getByTestId("new-note-button"));
        await d.type(d.page.getByTestId("new-note-title-input"), NEW_NOTE);
        await d.click(d.page.getByTestId("new-note-decision-toggle"));
        await d.click(d.page.getByTestId("new-note-pin-toggle"));
        await d.click(d.page.getByTestId("new-note-submit"));
        await d.page.getByTestId(`note-row-${NEW_NOTE}`).waitFor();
      },
    },
    {
      id: "checkin",
      chapter: "Weekly check-in",
      say: "The weekly check-in is your review on one page: shipped, overdue, stuck, blocked, next week, and decisions.",
      run: async (d) => {
        await nav(d, "/app/checkin");
        await d.scroll(500);
        await d.scroll(-500);
      },
    },
    {
      id: "partner",
      chapter: "Your partner's view",
      say: "Now let's switch to Sam. Alex logs out, and Sam signs in with his own account. On his Tasks page, under Mine, the task Alex just assigned is already waiting for him. When it's done, he ticks it off, and it moves to Completed for both of them.",
      run: async (d) => {
        await d.navClick('aside button:has-text("Log out")', "**/login**");
        await demoLogin(d, "PARTNER");
        await nav(d, "/app/tasks");
        await d.click(d.page.getByTestId("tasks-tab-mine"));
        const done = tasksPosted(d);
        await d.click(d.page.getByTestId(`task-complete-${NEW_TASK}`));
        await done;
      },
    },
    {
      id: "outro",
      chapter: "Wrap-up",
      say: "That's TaskPair: one shared plan for two, with an AI inbox that keeps agents in check. Thanks for watching.",
      run: (d) => d.titleCard({ title: "TaskPair", subtitle: "Plan together. Ship together.", ms: 2500 }),
    },
  ],
};
