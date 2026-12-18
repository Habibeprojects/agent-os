// Template type: DEFAULT. Change any value or scene; only the shape is fixed (default export with
// baseUrl and a non-empty scenes array, each scene with a unique id). Fields: references/spec-api.md.
// Demo spec: copy into the project (e.g. scripts/demo-video/demo.spec.mjs) and run from the
// project root:
//   node ~/.claude/skills/app-demo-video/scripts/run.mjs scripts/demo-video/demo.spec.mjs
//   --dry        hear/measure the narration first (seconds, cached)
//   --draft      fast preview encode; drop it for the final video
//   --lang all   record every language in `languages`
//   --only a,b   re-record just these scenes
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";

const ENGINE = path.join(os.homedir(), ".claude/skills/app-demo-video/scripts/engine.mjs");
const { loadEnvFile, env } = await import(pathToFileURL(ENGINE).href);

loadEnvFile(".env.test.local"); // test-account credentials live here, never in this file
// No login in this video? Delete the line above, the env() calls below, and start on the public page.

export default {
  // ---- where and what
  baseUrl: "https://your-app.example.com",
  goal: "onboarding", // onboarding | sales | investor | release | social | support | internal (references/goals.md)
  output: "scripts/demo-video/out", // add this folder to .gitignore
  fileName: "walkthrough.mp4",

  // ---- look
  viewport: "desktop", // desktop 1280x720 | hd 1920x1080 | laptop | mobile | vertical | square | {width,height}
  browser: { timezoneId: "Europe/London", locale: "en-GB", colorScheme: "light" },
  cursor: { color: "#111827", ripple: "rgba(99,91,255,.35)", rippleBorder: "rgba(99,91,255,.85)" },

  // ---- sound
  voice: {
    engine: "edge", // edge (natural, online) | sapi (Windows offline) | none (silent)
    name: "en-US-AndrewMultilingualNeural", // references/voices.md or scripts/voices.mjs
    rate: "+4%", // speed: -10% slower, +10% faster
    pitch: "+0Hz",
  },
  pronounce: { /* "Acme": "Ack-mee" */ }, // how the voice says a word; subtitles keep the spelling
  subtitles: "soft", // soft (toggle-able track + .srt) | burn (always visible; social, sales) | none
  music: null, // { file: "assets/music.mp3", volume: 0.12 }  ducks under the voice, fades in/out
  loudness: -16, // LUFS, the web/YouTube standard; null to leave levels alone

  // ---- output extras
  quality: "final", // final (slow, sharp, small) | draft (2-3x faster encode); --draft overrides
  encoder: "x264", // x264 | videotoolbox (Mac, very fast) | nvenc (NVIDIA) | qsv (Intel); falls back to x264
  thumbnail: true, // or { scene: "dashboard", offset: 2 }
  gif: false, // or { scene: "create-task", seconds: 8, width: 640 } for a README / social preview

  // ---- several languages from one spec (optional). Scene `say`/`chapter` become { en: "...", fr: "..." }.
  // languages: {
  //   en: { voice: { name: "en-US-AndrewMultilingualNeural" }, subtitleLanguage: "eng" },
  //   fr: { voice: { name: "fr-FR-RemyMultilingualNeural" }, subtitleLanguage: "fra" },
  //   ar: { voice: { name: "ar-MA-JamalNeural" }, subtitleLanguage: "ara" },
  // },

  // ---- off-camera data (optional). Create what the story needs; remove it afterwards.
  async setup({ newContext, baseUrl, lang }) {
    // const ctx = await newContext(); const p = await ctx.newPage(); … ; await ctx.close();
  },
  async cleanup({ newContext, baseUrl, lang }) {
    // archive/delete everything setup and the scenes created. Runs even if recording fails.
  },

  // ---- first frame (on camera, before scene 1)
  async start(d) {
    await d.goto("/login");
  },

  // ---- the story: one scene = one narration line + the actions that happen while it plays.
  // A scene lasts max(narration + gap, actions). Keep actions a bit shorter than the narration.
  scenes: [
    {
      id: "intro",
      chapter: "Signing in", // chapter markers in the MP4 + a YouTube chapter list
      say: "Welcome to Acme. In the next two minutes you'll see how to go from sign-in to your first finished task.",
      run: async (d) => {
        await d.pause(2500);
        await d.type('input[type="email"]', env("TEST_USER_EMAIL"));
        await d.fill('input[type="password"]', env("TEST_USER_PASSWORD"));
        await d.click('button[type="submit"]');
        await d.page.waitForURL("**/app**");
      },
    },
    {
      id: "dashboard",
      chapter: "Your dashboard",
      say: "This is your dashboard. Everything due today is at the top.",
      run: async (d) => {
        await d.zoom('[data-testid="today"]', { scale: 1.5, ms: 1500 }); // Screen-Studio style zoom
        await d.callout('[data-testid="new-task"]', "Start here"); // note bubble, readable on mute
      },
    },
    // { id: "shortcut", say: "Press Control K to search.", run: (d) => d.press("Control+K") },
    // { id: "outro", say: "Start free at acme dot com.", run: (d) => d.titleCard({ title: "Acme", subtitle: "acme.com", logo: "public/logo.png" }) },
  ],
};
