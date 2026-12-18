// Copy to beats.js and fill in. Strict shape: FILM + BEATS; every beat has dur (s), img or video, lines.
// Durations and line times come from scripts/beats_from_words.py (voice word times). Coordinates for svg labels:
// Flow 9:16 stills are 768x1376, shown at 1080x1920 cover => X = x*1.40625, Y = y*1.40625 - 7.5.
const FILM = { title: 'The goats that plant the forest', header: 'Field notes' };
const K = '../assets/flow/keys/';
const V = '../assets/flow/video/';
const BEATS = [
  // a clip beat: video plays (slowed if shorter than the beat); img is the fallback still
  { dur: 3.72, video: V + 'c1_goats_tree_a.mp4', img: K + 'scene-01.jpeg',
    lines: [{ t: 'Southern Morocco.', at: 0.2 }, { t: 'Goats live in the trees.', at: 1.6 }] },

  // a diagram beat: still + slow push (zoom) + ink labels that draw in (data-draw / data-at, seconds into the beat)
  { dur: 4.62, img: K + 'scene-05.jpeg', zoom: 0.03,
    lines: [{ t: 'Inside each fruit:', at: 0.2 }, { t: 'a hard nut,', at: 1.3 }, { t: 'the size of an acorn.', at: 2.4 }],
    svg: `
      <path class="ink" data-draw="0.8" data-dur=".6" d="M 700 836 L 800 800"/>
      <text data-at="1.1" x="812" y="812">fruit</text>` },

  // a dotted path revealed along its length by a mask path drawn the same way
  { dur: 7.3, img: K + 'scene-09.jpeg', zoom: 0.04,
    lines: [{ t: 'Hours later.', at: 0.2 }, { t: 'Far from the tree.', cls: 'sub', at: 5.5 }],
    svg: `
      <defs><mask id="m7" maskUnits="userSpaceOnUse" x="0" y="0" width="1080" height="1920">
        <path data-draw="2.8" data-dur="2.6" stroke="#fff" stroke-width="40" fill="none" d="M 366 1250 C 430 1060, 690 1010, 800 748"/></mask></defs>
      <path class="dot" mask="url(#m7)" d="M 366 1250 C 430 1060, 690 1010, 800 748"/>` },

  // a counter beat: big number counts up as the narrator says it; band: true fades the art behind the text
  { dur: 4.34, img: K + 'scene-10.jpeg', band: true,
    counter: { id: 'c1', to: 71, at: 0.25, dur: 0.6, suffix: '%' },
    lines: [{ t: '<span id="c1">0%</span>', cls: 'big', at: 0.2 }, { t: 'of the spat-out seeds', cls: 'sub', at: 1.3 }] },
];
