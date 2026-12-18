"""Scaffold a new 0-credit Cozy 3D Devlog HyperFrames + Three.js project.

Run:  python3 scaffold.py <project_dir> [--duration 41.5] [--rtl] [--skip-npm]
Creates:
  <project_dir>/index.html              (1080x1920 vertical canvas, 1:1 WebGL viewport, clean outlined Roblox HUD)
  <project_dir>/scripts/world3d.mjs     (deterministic Three.js starter rig: mulberry32, aimArm IK, makeNpc, golden-hour light, steam)
  <project_dir>/scripts/build_audio.py  (cozy Karplus-Strong acoustic guitar + customizable Foley SFX generator)
  <project_dir>/lib/three.module.min.js (local bundled Three.js — zero network fetches during render)
  <project_dir>/assets/  <project_dir>/out/

Needs: python3 3.9+ (stdlib only); Node/npm (for bundling local three@0.170.0 unless --skip-npm).
"""
import argparse
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

INDEX_TEMPLATE = """<!doctype html>
<html
  lang="{lang_attr}"
  data-composition-variables='[{{"id":"caption_hook","type":"string","label":"Opening Caption","default":"Day 1 of building a\\ncozy 3D job game!"}},{{"id":"comment_user","type":"string","label":"Commenter Name","default":"Viewer"}},{{"id":"comment_text","type":"string","label":"Comment Text","default":"Can you add a new station next?"}}]'
>
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      :root {{
        --bg: #000000;
        --ink: #ffffff;
        --font-display: "Outfit", "Nunito", sans-serif;
      }}
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{
        width: 1080px; height: 1920px; overflow: hidden;
        background: var(--bg); font-family: var(--font-display);
      }}
      #root {{ position: relative; width: 1080px; height: 1920px; background: #000000; overflow: hidden; }}
      #top-bar {{
        position: absolute; left: 0; top: 0; width: 1080px; height: 420px;
        display: flex; align-items: flex-end; justify-content: center;
        padding: 0 72px 46px 72px; z-index: 20;
      }}
      #top-caption {{
        color: #ffffff; font-size: 56px; font-weight: 700; line-height: 1.22;
        text-align: center; white-space: pre-line; letter-spacing: -0.015em;
        text-shadow: 0 3px 14px rgba(0, 0, 0, 0.55);
      }}
      #viewport {{
        position: absolute; left: 0; top: 420px; width: 1080px; height: 1080px;
        overflow: hidden; background: #1b140e; z-index: 10;
      }}
      #gl-canvas {{ display: block; width: 1080px; height: 1080px; }}
      #vignette {{
        position: absolute; inset: 0; pointer-events: none; z-index: 11;
        background: linear-gradient(to bottom, rgba(16, 10, 6, 0.48) 0%, rgba(16, 10, 6, 0.16) 24%, rgba(0, 0, 0, 0) 42%, rgba(22, 12, 6, 0.28) 100%);
      }}
      #scene-fade {{ position: absolute; inset: 0; background: #1c130c; opacity: 0; pointer-events: none; z-index: 12; }}
      #obj-hud {{ position: absolute; top: 106px; left: 0; width: 100%; text-align: center; z-index: 15; pointer-events: none; }}
      #obj-title {{
        color: #ffffff; font-size: 36px; font-weight: 800; letter-spacing: -0.01em;
        text-shadow: 0 2px 10px rgba(0,0,0,0.95), 0 0 3px rgba(0,0,0,1), 1px 1px 0 rgba(0,0,0,0.9), -1px -1px 0 rgba(0,0,0,0.9);
      }}
      #obj-sub {{
        margin-top: 3px; color: #fffaf2; font-size: 28px; font-weight: 700;
        text-shadow: 0 2px 9px rgba(0,0,0,0.95), 0 0 3px rgba(0,0,0,1), 1px 1px 0 rgba(0,0,0,0.9), -1px -1px 0 rgba(0,0,0,0.9);
      }}
      #key-hints {{
        position: absolute; bottom: 66px; left: 50%; transform: translateX(-50%);
        display: flex; gap: 18px; align-items: center; z-index: 15; pointer-events: none;
      }}
      .k-pill {{
        display: inline-flex; align-items: center; gap: 10px; padding: 9px 18px; border-radius: 999px;
        background: rgba(18, 15, 12, 0.72); border: 1.5px solid rgba(255, 255, 255, 0.25);
        color: #ffffff; font-size: 22px; font-weight: 600; white-space: nowrap;
      }}
      .k-badge {{
        display: inline-block; padding: 3px 10px; border-radius: 999px;
        background: rgba(255, 255, 255, 0.16); border: 1.5px solid rgba(255, 255, 255, 0.7);
        font-size: 16px; font-weight: 800; letter-spacing: 0.04em;
      }}
      #game-cursor {{ position: absolute; left: 50%; top: 50%; width: 28px; height: 28px; z-index: 16; pointer-events: none; }}
      #npc-prompt {{
        position: absolute; left: 18%; top: 42%; display: flex; align-items: center; gap: 12px;
        padding: 10px 18px; border-radius: 14px; background: rgba(24, 20, 17, 0.78);
        border: 1.5px solid rgba(255, 255, 255, 0.28); color: #ffffff; z-index: 16; opacity: 0; pointer-events: none;
      }}
      .e-key {{
        width: 38px; height: 38px; border-radius: 9px; border: 2px solid #ffffff;
        display: flex; align-items: center; justify-content: center; font-size: 22px; font-weight: 800;
      }}
      .e-meta {{ display: flex; flex-direction: column; line-height: 1.15; }}
      .e-name {{ font-size: 18px; color: #dfd6ca; font-weight: 600; }}
      .e-act {{ font-size: 24px; color: #ffffff; font-weight: 700; }}
      #npc-dialogue {{
        position: absolute; bottom: 136px; left: 50%; transform: translateX(-50%);
        color: #fff8ec; font-size: 30px; font-weight: 800; white-space: nowrap; opacity: 0; z-index: 17; pointer-events: none;
        text-shadow: 0 2px 10px rgba(0,0,0,0.95), 0 0 4px rgba(0,0,0,1), 1.5px 1.5px 0 rgba(0,0,0,0.9), -1.5px -1.5px 0 rgba(0,0,0,0.9);
      }}
      #comment-card {{
        position: absolute; left: 50%; top: 1358px; width: 820px; padding: 24px 28px; border-radius: 22px;
        background: #ffffff; box-shadow: 0 14px 36px rgba(0, 0, 0, 0.45);
        display: flex; align-items: flex-start; gap: 20px; opacity: 0; z-index: 25; pointer-events: none;
      }}
      .c-avatar {{
        width: 68px; height: 68px; border-radius: 999px; background: linear-gradient(135deg, #f5b96b, #c96d3b);
        flex-shrink: 0; display: flex; align-items: center; justify-content: center; color: #ffffff; font-size: 32px; font-weight: 800;
      }}
      .c-body {{ flex: 1; }}
      .c-user {{ color: #777777; font-size: 26px; font-weight: 600; }}
      .c-text {{ margin-top: 4px; color: #161823; font-size: 31px; font-weight: 700; line-height: 1.25; }}
      .c-meta {{ margin-top: 8px; display: flex; justify-content: space-between; color: #8a8b91; font-size: 23px; font-weight: 600; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{duration}" data-width="1080" data-height="1920" data-fps="30">
      <div id="top-bar" class="clip" data-start="0" data-duration="{duration}" data-track-index="1" data-layout-allow-caption-zone data-layout-allow-safe-zone>
        <div id="top-caption" {dir_attr}data-var-text="caption_hook" data-layout-allow-safe-zone>Day 1 of building a
cozy 3D job game!</div>
      </div>

      <div id="viewport" class="clip" data-start="0" data-duration="{duration}" data-track-index="0" data-layout-allow-overflow>
        <canvas id="gl-canvas" width="1080" height="1080"></canvas>
        <div id="vignette" data-layout-ignore></div>
        <div id="scene-fade" data-layout-ignore></div>

        <div id="obj-hud" {dir_attr}data-layout-allow-overlap data-layout-ignore>
          <div id="obj-title">Task Title</div>
          <div id="obj-sub">Step instruction</div>
        </div>

        <div id="npc-prompt" data-layout-allow-overlap data-layout-ignore>
          <div class="e-key">E</div>
          <div class="e-meta">
            <span class="e-name">Customer</span>
            <span class="e-act">Serve</span>
          </div>
        </div>

        <div id="npc-dialogue" {dir_attr}data-layout-allow-overlap data-layout-ignore>Here is your order!</div>
        <div id="key-hints" data-layout-allow-overlap data-layout-ignore></div>

        <svg id="game-cursor" viewBox="0 0 28 28" data-layout-ignore>
          <path d="M4 2 L4 22 L10 16.5 L14.5 25 L17.8 23.4 L13.4 15 L21 15 Z" fill="#ffffff" stroke="#181512" stroke-width="2" stroke-linejoin="round" />
        </svg>
      </div>

      <div id="comment-card" class="clip" data-start="0" data-duration="{duration}" data-track-index="2" data-layout-allow-overlap>
        <div class="c-avatar">V</div>
        <div class="c-body">
          <div class="c-user" data-var-text="comment_user">Viewer</div>
          <div class="c-text" {dir_attr}data-var-text="comment_text">Can you add a new station next?</div>
          <div class="c-meta"><span>1d &nbsp;&nbsp; Reply</span><span>&#9825; 125</span></div>
        </div>
      </div>

      <audio id="soundtrack" class="clip" src="assets/soundtrack.wav" data-start="0" data-duration="{duration}" data-track-index="3" data-volume="1"></audio>
    </div>

    <script type="module">
      import {{ initWorld3D }} from "./scripts/world3d.mjs";

      window.__hf = window.__hf || {{}};
      window.__hf.buildReady = window.__hf.buildReady || {{}};
      window.__timelines = window.__timelines || {{}};

      let engine = null;
      const ready = (async () => {{
        engine = initWorld3D(document.getElementById("gl-canvas"));
        engine.renderAt(0);
      }})();
      window.__hf.buildReady["world3d"] = ready;

      const tl = gsap.timeline({{ paused: true }});
      tl.set("#root", {{ opacity: 1 }}, 0);
      tl.set("#root", {{ opacity: 1 }}, {end_t});
      window.__timelines["main"] = tl;

      window.addEventListener("hf-seek", (e) => {{
        const t = e.detail && typeof e.detail.time === "number" ? e.detail.time : 0;
        if (engine) engine.renderAt(t);
        else if (e.detail && e.detail.waitUntil) e.detail.waitUntil(ready.then(() => engine.renderAt(t)));
      }});
    </script>
  </body>
</html>
"""

WORLD3D_STARTER = """import * as THREE from "../lib/three.module.min.js";

export function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
export const lerp = (a, b, u) => a + (b - a) * u;
export const smoothstep = (a, b, x) => {
  const u = clamp((x - a) / (b - a), 0, 1);
  return u * u * (3 - 2 * u);
};

export function makeTex(w, h, drawFn, repeatX = 1, repeatY = 1) {
  const c = document.createElement("canvas");
  c.width = w; c.height = h;
  drawFn(c.getContext("2d"), w, h);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeatX, repeatY);
  return tex;
}

// World-space articulated Roblox-style arm anchored at grip origin (0,0,0); forearm extends +Z to shoulder!
export function makeArticulatedArm(skinMat, sleeveMat, side = 1) {
  const g = new THREE.Group();
  const box = (w, h, d, m) => { const x = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); x.castShadow = x.receiveShadow = true; return x; };
  const palm = box(0.088, 0.042, 0.088, skinMat); palm.position.set(0, 0.008, 0.032); g.add(palm);
  for (let i = 0; i < 4; i++) {
    const fx = (-0.032 + i * 0.0215) * side;
    const f1 = box(0.019, 0.024, i === 1 || i === 2 ? 0.055 : 0.048, skinMat);
    f1.position.set(fx, 0.004, -0.026); f1.rotation.x = 0.42; g.add(f1);
    const f2 = box(0.018, 0.022, 0.036, skinMat);
    f2.position.set(fx, -0.014, -0.048); f2.rotation.x = 1.05; g.add(f2);
  }
  const thumb = box(0.026, 0.028, 0.068, skinMat);
  thumb.position.set(-0.052 * side, -0.002, -0.002); thumb.rotation.set(0.25, 0.48 * side, 0); g.add(thumb);
  const wrist = new THREE.Mesh(new THREE.CylinderGeometry(0.038, 0.044, 0.08, 10), skinMat);
  wrist.rotation.x = Math.PI / 2; wrist.position.set(0, 0.008, 0.095); g.add(wrist);
  const forearm = box(0.092, 0.088, 0.42, skinMat); forearm.position.set(0, 0.008, 0.32); g.add(forearm);
  const cuff = box(0.104, 0.100, 0.26, sleeveMat); cuff.position.set(0, 0.008, 0.62); g.add(cuff);
  return g;
}

// Physically connect fingers to gripWorldPos and forearm back to shoulderWorldPos!
// REMINDER: when camera faces +Z, screen-left is +X and screen-right is -X!
export function aimArm(arm, gripWorldPos, shoulderWorldPos, roll = 0) {
  arm.visible = true;
  arm.position.copy(gripWorldPos);
  arm.lookAt(shoulderWorldPos);
  if (roll) arm.rotateZ(roll);
}

export function initWorld3D(canvas) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance", preserveDrawingBuffer: true });
  renderer.setSize(1080, 1080, false);
  renderer.setPixelRatio(1);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.15;
  renderer.outputColorSpace = THREE.SRGBColorSpace;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0xdca064);
  scene.fog = new THREE.FogExp2(0x987252, 0.032);

  const camera = new THREE.PerspectiveCamera(60, 1.0, 0.04, 40);
  scene.add(camera);

  scene.add(new THREE.HemisphereLight(0xffe9ca, 0x6f513a, 1.05));
  const sun = new THREE.DirectionalLight(0xffcb88, 2.6);
  sun.position.set(-1.5, 4.4, -4.5); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.bias = -0.0008; scene.add(sun);

  const floor = new THREE.Mesh(new THREE.BoxGeometry(9, 0.1, 8), new THREE.MeshStandardMaterial({ color: 0x82705c, roughness: 0.85 }));
  floor.position.set(0, -0.05, 2); floor.receiveShadow = true; scene.add(floor);

  const counter = new THREE.Mesh(new THREE.BoxGeometry(4, 0.9, 0.8), new THREE.MeshStandardMaterial({ color: 0xa3917b, roughness: 0.8 }));
  counter.position.set(0, 0.45, 0); counter.castShadow = counter.receiveShadow = true; scene.add(counter);

  const armL = makeArticulatedArm(new THREE.MeshStandardMaterial({ color: 0xeaa96e, roughness: 0.54 }), new THREE.MeshStandardMaterial({ color: 0xdc985e, roughness: 0.62 }), -1);
  const armR = makeArticulatedArm(new THREE.MeshStandardMaterial({ color: 0xeaa96e, roughness: 0.54 }), new THREE.MeshStandardMaterial({ color: 0xdc985e, roughness: 0.62 }), 1);
  scene.add(armL, armR);
  const shL = new THREE.Vector3(), shR = new THREE.Vector3();

  function renderAt(t) {
    camera.position.set(Math.sin(t * 0.4) * 0.2, 1.54, 1.75);
    camera.lookAt(0, 1.15, 0);
    camera.updateMatrixWorld();
    shL.set(-0.34, -0.30, 0.06).applyMatrix4(camera.matrixWorld);
    shR.set(0.34, -0.30, 0.06).applyMatrix4(camera.matrixWorld);
    aimArm(armL, new THREE.Vector3(-0.22, 0.96, 0.12), shL, -0.2);
    aimArm(armR, new THREE.Vector3(0.22, 0.96, 0.12), shR, 0.2);
    renderer.render(scene, camera);
  }
  return { renderAt };
}
"""


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    ap = argparse.ArgumentParser(description="Scaffold a 0-credit Cozy 3D Devlog HyperFrames project.")
    ap.add_argument("project_dir", help="Target directory for the new project")
    ap.add_argument("--duration", type=float, default=41.5, help="Timeline duration in seconds (default: 41.5)")
    ap.add_argument("--rtl", action="store_true", help="Add dir='rtl' on caption & HUD blocks for Arabic dialects")
    ap.add_argument("--skip-npm", action="store_true", help="Skip installing local three@0.170.0 into lib/")
    args = ap.parse_args()

    proj = os.path.abspath(args.project_dir)
    for sub in ("lib", "scripts", "assets", "out"):
        os.makedirs(os.path.join(proj, sub), exist_ok=True)

    # Minimal hyperframes.json & meta.json
    hf_json = os.path.join(proj, "hyperframes.json")
    if not os.path.exists(hf_json):
        open(hf_json, "w", encoding="utf-8").write(
            '{\n  "paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"},\n'
            '  "media": {"autoProxy": true},\n  "authoringSkill": "hyperframes"\n}\n'
        )

    idx_path = os.path.join(proj, "index.html")
    if not os.path.exists(idx_path):
        open(idx_path, "w", encoding="utf-8").write(INDEX_TEMPLATE.format(
            lang_attr="ar" if args.rtl else "en",
            dir_attr='dir="rtl" ' if args.rtl else "",
            duration=f"{args.duration:g}",
            end_t=f"{max(0.1, args.duration - 0.01):.2f}",
        ))
    w_path = os.path.join(proj, "scripts", "world3d.mjs")
    if not os.path.exists(w_path):
        open(w_path, "w", encoding="utf-8").write(WORLD3D_STARTER)
    aud_src = os.path.join(HERE, "build_audio_template.py")
    aud_dst = os.path.join(proj, "scripts", "build_audio.py")
    if os.path.exists(aud_src) and not os.path.exists(aud_dst):
        shutil.copyfile(aud_src, aud_dst)

    three_dst = os.path.join(proj, "lib", "three.module.min.js")
    if not args.skip_npm and not os.path.exists(three_dst):
        print("Installing local three@0.170.0 into lib/three.module.min.js ...")
        subprocess.run(["npm", "init", "-y"], cwd=proj, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["npm", "install", "--no-save", "three@0.170.0"], cwd=proj, check=True)
        shutil.copyfile(os.path.join(proj, "node_modules", "three", "build", "three.module.min.js"), three_dst)

    print(f"Scaffolded Cozy 3D Devlog project at: {proj}")
    print("Next steps:")
    print(f"  1. Edit {os.path.join(proj, 'scripts', 'world3d.mjs')} & index.html for your cultural world and scenes")
    print(f"  2. Run: python3 {aud_dst} --duration {args.duration:g} --out {os.path.join(proj, 'assets', 'soundtrack.wav')}")
    print("  3. Run HyperFrames check + snapshot + render with HYPERFRAMES_NO_TELEMETRY=1")


if __name__ == "__main__":
    main()
