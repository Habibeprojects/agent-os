"""Turn an approved episode.json into the exact prompts for Google Flow: character sheets, places, clips, covers.

Run:  python3 make_prompts.py <episode.json>
Writes next to the episode file:
  prompts/portraits.json  prompts/places.json  prompts/keyframes.json  prompts/clips.json  prompts/covers.json
        lists of {"save_as", "scene"}: each "scene" is one scene of a Flow tool call; save its result as "save_as"
  prompts/PROMPTS.md      the same prompts, readable, to paste into Flow (or another image tool) by hand
Two video modes (series.video_mode):
  "reference" (default): no keyframes. Each clip gets the character sheets (cast/<id>) and the empty place picture
      (places/<id>) as reference images, and the video model stages the moving shot itself. This is how the largest
      open-source drama tools work (Toonflow, huobao-drama), and it avoids clips that open on a posed still.
  "keyframe": one still per clip, used as the first frame. For a shot whose composition must be locked; a single clip
      can ask for it with "keyframe": true.
A clip with "shots" becomes 2-4 shots joined by hard cuts at exact seconds, each with its size, camera move and sound
effect; lines are placed in the shot where they start. Characters are named in the prompt by their video_id (a
description), never by a name the model cannot see. Stdlib only.
"""
import glob
import json
import os
import sys

VIDEO_MODEL = "Omni 1.2 Flash"
ORDINAL = ("first", "second", "third")
# beats whose spoken line admits or plans a wrong: with a cast of realistic people Flow refused exactly these
# (13 Dec 2026), so they are made first. A clip can also carry "risk": true.
RISK_BEATS = ("secret", "plot")


def tie(cast, ids, n_portraits, people):
    """One sentence per character. With people, each name is tied to its portrait among the reference images."""
    out = []
    for j, i in enumerate(ids):
        c = cast[i]
        if people and j < n_portraits:
            out.append(f"{c['name'][0].upper() + c['name'][1:]} is the {c.get('person', 'person')} in the "
                       f"{ORDINAL[j]} reference image, with "
                       f"exactly that face: {c['short']}.")
        else:
            out.append(f"{c['name']} is {c['short']}.")
    return " ".join(out)


def vid(cast, cid):
    """How a video prompt names a character after the clip has introduced it (see intro())."""
    return cast[cid]["name"]


def intro(cast, cid):
    """The frozen line that tells the model who a name is: same words in every clip of the series."""
    c = cast[cid]
    label = f", {c['video_id']}," if c.get("video_id") else ""
    return f"{c['name']}{label} is {c.get('video_short', c['short']).rstrip('.')}."


SHEET = ("Character reference sheet on a plain white background, one character only. Left third: a large head-and-"
         "shoulders close-up facing the camera, neutral expression, mouth closed. Right two thirds: the same character "
         "full body three times at the same height, seen from the front, from the side (90 degrees) and from the back, "
         "neutral standing pose. Even soft studio light, no shadows on the background. Consistency matters more than "
         "beauty. No text, no labels, no letters.")


def credits(sec, tool="omni-flash", resolution="720p", plan=None, per_clip=None):
    if per_clip is not None:
        return int(per_clip)
    if tool == "veo-lite":
        return 5 if plan == "ultra" else 10  # Ultra 5 cr/clip, Pro 10 cr/clip (Flow checks live quote)
    if resolution == "360p":
        return min(sec, 10) + 2 * max(0, sec - 10)
    return 3 * min(sec, 10) + 6 * max(0, sec - 10)


def find(folder, stem):
    hits = [p for ext in ("jpeg", "jpg", "png") for p in glob.glob(os.path.join(folder, f"{stem}.{ext}"))]
    return os.path.abspath(hits[0]) if hits else None


def listing(names):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def default_accent(lang):
    low = (lang or "").lower()
    if any(k in low for k in ("fusha", "msa", "modern standard")):
        return "clear expressive Modern Standard Arabic (Fusha) storytelling cadence, crisp pronunciation"
    if "algerian" in low:
        return ("authentic everyday Algiers Algerian Darija street accent, natural colloquial Algerian pronunciation — "
                "never Modern Standard Arabic, never Moroccan or Egyptian")
    if "tunisian" in low:
        return ("authentic everyday Tunis Tunisian Darija street accent, natural colloquial Tunisian pronunciation — "
                "never Modern Standard Arabic, never Moroccan or Egyptian")
    if any(k in low for k in ("darija", "moroccan")):
        return ("authentic everyday Moroccan Darija accent (Casablanca/Marrakech street cadence), "
                "natural colloquial Moroccan pronunciation — never Modern Standard Arabic, never Egyptian or Gulf Arabic")
    if any(k in low for k in ("egyptian", "masri")):
        return ("authentic everyday Cairo Egyptian Arabic (Masri) street accent, natural colloquial Egyptian "
                "pronunciation (hard g for ج) — never Modern Standard Arabic, never Gulf or Moroccan")
    if any(k in low for k in ("iraqi", "baghdadi")):
        return ("authentic everyday Baghdadi Iraqi Arabic street accent, natural colloquial Iraqi cadence (g/ch sounds "
                "where natural) — never Modern Standard Arabic, never Egyptian or Levantine")
    if any(k in low for k in ("saudi white", "saudi", "riyadh", "najdi", "hijazi")):
        return ("authentic everyday Saudi White Dialect (natural modern urban Saudi Arabic spoken across Riyadh and Jeddah — "
                "clear, relaxed, colloquial Saudi pronunciation — never Modern Standard Arabic, never Egyptian or Levantine)")
    if any(k in low for k in ("gulf", "khaleeji", "emirati", "kuwaiti")):
        return ("authentic everyday Gulf Khaleeji Arabic street accent (Riyadh/Dubai cadence), natural colloquial Gulf "
                "pronunciation — never Modern Standard Arabic, never Egyptian")
    if any(k in low for k in ("levantine", "shami", "syrian", "lebanese", "jordanian", "palestinian")):
        return ("authentic everyday Levantine Shami Arabic street accent (Damascus/Beirut/Amman cadence), natural "
                "colloquial Levantine pronunciation — never Modern Standard Arabic")
    if "english" in low:
        return "natural everyday conversational English with contractions and lively street rhythm"
    if "french" in low:
        return "natural everyday spoken French with casual rhythm — never stiff textbook French"
    if "spanish" in low:
        return "natural everyday conversational Spanish with lively street rhythm"
    return None


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__)
    path = os.path.abspath(sys.argv[1])
    root = os.path.dirname(path)
    E = json.load(open(path, encoding="utf-8"))
    S, cast, places, clips = E["series"], E["cast"], E["places"], E["clips"]
    style = S["style"]  # an adjective phrase, e.g. "3D animated family-film"
    render = S.get("render", "Soft stylised CGI, shallow depth of field.")
    aspect = S.get("aspect", "9:16")
    lang = S["language"]
    cast_kind = S.get("cast_kind") or "animals"
    people = cast_kind in ("people", "humans")  # a cast of realistic people: references/human-cast.md
    living = cast_kind in ("fruits", "vegetables", "produce", "food", "objects", "vehicles", "robots", "body", "fantasy", "hybrid", "custom")
    voice_mode = S.get("voice_mode") or "flow"
    video_tool = S.get("video_tool") or ("veo-lite" if voice_mode == "external" else "omni-flash")
    flow_plan = S.get("flow_plan")
    per_clip_cr = S.get("credits_per_clip")
    model_label = "Veo 3.1 - Lite" if video_tool == "veo-lite" else VIDEO_MODEL
    init_res = S.get("initial_resolution") or ("720p" if video_tool == "veo-lite" else "360p")
    download_quality = S.get("download_quality") or "upscaled"
    accent = S.get("accent") or default_accent(lang)
    noun = "people" if people else "characters"
    image_model = S.get("image_model")
    # pictures cost 0 credits, so their cap is 0; series.image_max_credits raises it only when Flow shows a stale
    # badge on the image tab and refuses a free picture (references/troubleshooting.md)
    img_cap = int(S.get("image_max_credits", 0))
    video_mode = S.get("video_mode") or "reference"
    os.makedirs(os.path.join(root, "prompts"), exist_ok=True)

    # 1. portraits: one per on-screen character; the first one sets the style, the others copy it
    portraits, first = [], None
    for cid, c in cast.items():
        if not c.get("on_screen", True):
            continue
        if people:  # each face is cast in words and drawn on its own: a reference picture would copy its face
            scene = {"type": "image", "aspect_ratio": "3:4", "variants": 2, "max_credits": img_cap,
                     "prompt": "An ordinary unedited photograph of a fictional person who does not exist, waist-up, like "
                               "a frame a documentary photographer took in passing with a small hand-held camera. "
                               f"{c['name']}: {c['look']} Standing in the open shade of a doorway on an overcast day, "
                               f"facing the camera, {c.get('mood', 'calm')} neutral expression, mouth closed, a plain "
                               "pale plaster wall behind. Light: soft flat grey daylight from the open sky, even on the "
                               "whole face. The skin is matte and dry, with uneven tone. Natural muted colours, light "
                               "grain, slightly soft focus, exactly as it came out of the camera. No text, no watermark."}
            if image_model:
                scene["model"] = image_model
            portraits.append({"save_as": f"cast/{cid}", "scene": scene})
            continue
        if living:
            lead = (f"Full-body 3D animated character portrait of a living anthropomorphic character, {style} style "
                    f"({render.rstrip('.')})." if first is None else
                    f"Full-body 3D animated character portrait of a living anthropomorphic character in exactly the "
                    f"same {style} style, rendering, surface texture and lighting as the reference image, but a "
                    "different character.")
            tail = ("Expressive eyes and mouth integrated cleanly into the character's form, no uncanny human nose, "
                    "neutral standing pose facing the camera, plain warm beige studio background, soft even light. No text.")
        else:
            lead = (f"Full-body character portrait, {style} style ({render.rstrip('.')})." if first is None else
                    f"Full-body character portrait in exactly the same {style} style, rendering and lighting as the "
                    "reference image, but a different character.")
            tail = "Neutral standing pose facing the camera, plain warm beige studio background, soft even light. No text."
        scene = {"type": "image", "aspect_ratio": "3:4", "max_credits": img_cap,
                 "prompt": f"{lead} {c['name']}: {c['look']} {tail}"}
        if video_mode == "reference":
            same = ("" if first is None else " Exactly the same style, rendering and surface texture as the reference "
                    "image, but a different character.")
            scene = {"type": "image", "aspect_ratio": "16:9", "max_credits": img_cap,
                     "prompt": f"{SHEET} Style: {style} ({render.rstrip('.')}).{same} The character: {c['look']}"}
        if image_model:
            scene["model"] = image_model
        if first is not None:
            scene["reference_images"] = [find(os.path.join(root, "cast"), first) or f"FILL: portrait of {first}"]
        else:
            first = cid
        portraits.append({"save_as": f"cast/{cid}", "scene": scene})

    # 2a. places: one empty picture of each place, no people; in reference mode it rides along on every clip there
    place_pics = []
    for pid, p in places.items():
        scene = {"type": "image", "aspect_ratio": aspect, "max_credits": img_cap,
                 "prompt": f"Empty establishing picture of a place for an original {style} story ({render.rstrip('.')}). "
                           f"{p['look']} Nobody in the picture: no people, no characters, no animals. Eye-level, the "
                           "whole space readable, clear light. No text, no letters, no signs."}
        if image_model:
            scene["model"] = image_model
        place_pics.append({"save_as": f"places/{pid}", "scene": scene})

    # 2b. keyframes: one still per clip; refs = the characters' portraits + the first keyframe drawn in that place.
    #     Reference mode draws them only for clips that ask ("keyframe": true).
    place_first = {}
    for c in clips:
        place_first.setdefault(c["place"], c["n"])
    keyframes = []
    for c in clips:
        if video_mode == "reference" and not c.get("keyframe"):
            continue
        on = c["on_screen"]
        only = (f"Only {cast[on[0]]['name']} in the picture, nobody else." if len(on) == 1 else
                f"Only these {len(on)} {noun} in the picture, nobody else.")
        refs = [find(os.path.join(root, "cast"), i) or f"FILL: portrait of {i}" for i in on][:3]
        same = ""
        if place_first[c["place"]] != c["n"]:
            refs = refs[:2] + [find(os.path.join(root, "keys"), f"k{place_first[c['place']]:02d}")
                               or f"FILL: keyframe of clip {place_first[c['place']]}"]
            same = (f" Same room architecture, props and world as the last reference picture, but {c['light'].rstrip('.')}, "
                    f"and shot from a COMPLETELY DIFFERENT camera angle and shot distance — never copy the camera position or layout of the reference image."
                    if c.get("light") else
                    " Same room architecture, props, world and lighting as the last reference picture, but shot from a COMPLETELY DIFFERENT camera angle and shot distance — never copy the camera position or layout of the reference image.")
        who = tie(cast, on, len(refs) - (1 if same else 0), people)
        scene = {"type": "image", "aspect_ratio": aspect, "max_credits": img_cap, "reference_images": refs[:3],
                 "prompt": f"{style[0].upper() + style[1:] if people else style} still, vertical "
                           f"{c.get('framing', 'mid shot from the waist up')}. "
                           f"{places[c['place']]['look']}{same} {who} {c['still']} {only} Faces large and clearly "
                           f"visible, mouths closed or just starting to speak. {render} No text, no letters, no signs."}
        if people:
            scene["variants"] = 2
        if image_model:
            scene["model"] = image_model
        keyframes.append({"save_as": f"keys/k{c['n']:02d}", "scene": scene})

    # 3. voiced clips: the keyframe comes to life; lines in the target language, in quotes, on a timeline
    scenes = []
    for c in clips:
        on, sec = c["on_screen"], c["seconds"]
        speakers = []
        for r in c["timeline"]:
            if r.get("line") and r["who"] not in speakers:
                speakers.append(r["who"])
        narr = [s for s in speakers if not cast[s].get("on_screen", True)]
        live = [s for s in speakers if s not in narr]
        desc = "In this clip: " + " ".join(intro(cast, i) for i in on)
        if narr and not live:
            rule = (f"NOBODY on screen speaks: {listing([vid(cast, i) for i in on])} "
                    f"keep{'s' if len(on) == 1 else ''} the mouth closed for the whole clip, lips never move. "
                    "The only voice is an off-screen narrator, a storyteller voice-over.")
        elif len(live) == 1:
            silent = [vid(cast, i) for i in on if i != live[0]]
            rule = f"ONLY {vid(cast, live[0])} speaks, and only the words in quotes."
            if silent:
                rule += (f" {listing(silent)} stay{'s' if len(silent) == 1 else ''} silent with the mouth closed "
                         "for the whole shot.")
        elif live:
            rule = ("They speak one after the other, never at the same time, only the words in quotes; whoever is "
                    "not speaking keeps the mouth closed.")
        else:
            rule = "Nobody speaks."
        if narr and live:  # a character's line and the narrator's in one clip
            rule += (" The other voice is an off-screen narrator, a storyteller voice-over: while the narrator "
                     "speaks, nobody on screen moves the lips.")
        def row_text(r, span=None):
            act = (r.get("action") or "").rstrip(". ")
            lead = f"{span}: " if span else ""
            if not r.get("line"):
                return f"{lead}{act}." if act else ""
            name = vid(cast, r["who"])
            if r["who"] in narr:  # action = a full sentence about the picture
                return f"{lead}{act + '. ' if act else ''}The narrator says in {lang}: \"{r['line']}\""
            if len(live) > 1:     # action = a verb phrase about the speaker
                return f"{lead}{name + ' ' + act + '. ' if act else ''}ONLY {name} speaks, in {lang}: \"{r['line']}\""
            return f"{lead}{name} {act + ' and says' if act else 'says'} in {lang}: \"{r['line']}\""

        rows, prev = [], 0.0
        for r in c["timeline"]:
            rows.append((prev, r["to"], r))
            prev = r["to"]
        shots = c.get("shots") or []
        if shots:
            cuts = [s["to"] for s in shots[:-1]]
            body = [f"This clip is {len(shots)} shots joined by hard cuts at "
                    f"{listing([f'{t:g} s' for t in cuts])}; no fades, no dissolves."]
            s0 = 0.0
            for k, s in enumerate(shots):
                s1 = s["to"]
                who = vid(cast, s["on"]) if s.get("on") in cast else "the whole place"
                inside = [row_text(r) for a, b, r in rows if s0 - 0.05 <= a < s1 - 0.05]
                spill = [r for a, b, r in rows if a < s0 - 0.05 < b - 0.05 and r.get("line")]
                txt = f"Shot {k + 1} ({s0:g}-{s1:g} s), on {who}: {s.get('size', 'medium close-up')}"
                txt += f", {s['camera']}." if s.get("camera") else "."
                if s.get("action"):
                    txt += f" {s['action'][0].upper() + s['action'][1:].rstrip('.')}."
                if spill:
                    txt += f" The line of {vid(cast, spill[0]['who'])} continues over this shot."
                txt += " " + " ".join(t for t in inside if t)
                if s.get("sfx"):
                    txt += f" Sound effect: {s['sfx'].rstrip('.')}, sharp, clear and loud, exactly on the action."
                body.append(txt.strip())
                s0 = s1
            body.append("Cut in the middle of movement, never on a still pose.")
            timeline = " ".join(body)
        else:
            timeline = "Timeline: " + " ".join(row_text(r, f"{a:g}-{b:g} s") for a, b, r in rows)
            if c.get("sfx"):
                timeline += f" Sound effects: {c['sfx'].rstrip('.')}, sharp, clear and loud, exactly on the action."
        voices = " ".join(f"{'Narrator' if s in narr else vid(cast, s)}'s voice: {cast[s]['voice'].rstrip('.')}."
                          for s in speakers)
        amb = places[c["place"]].get("ambience", "room tone")
        for lead in ("very quiet ", "quiet "):  # the sentence below already says "very quiet"
            if amb.lower().startswith(lead):
                amb = amb[len(lead):]
        accent_cue = f" Accent: {accent.rstrip('.')}." if (accent and speakers and voice_mode == "flow") else ""
        if voice_mode == "external":
            sound_cue = (f"Lip movement and facial acting match the exact rhythm of the dialogue (the final voices are "
                         f"added later). Sound: every sound effect sharp and present, quiet {amb}, no music.")
        else:
            sound_cue = (f"Lip movement matches the words. Sound: the voice{'s' if len(speakers) > 1 else ''} clear "
                         f"and close, every sound effect sharp and present, quiet {amb}, no music.")
        use_key = video_mode == "keyframe" or c.get("keyframe")
        if shots:
            cam = ""
        elif use_key:
            cam = f"One continuous shot, {c.get('camera', 'slow push-in')}, "
        else:
            cam = c.get("camera", "handheld camera that follows the action")
            cam = f"{cam[0].upper() + cam[1:]}, "
        opening = "" if use_key else (f"At 0 s everyone is already in place: {c['still'].rstrip('.')}. Nobody enters "
                                      "the frame afterwards. " if c.get("still") else "")
        last = c is clips[-1] and c.get("beat") == "cliffhanger"
        hold = (" The last shot stops at the peak of the moment, hands still in the air, the truth half shown; the "
                "final half second holds still. No calming, no wrap-up." if last else "")
        prompt = (f"No subtitles, no captions, no text, no letters on lights, screens or walls. {cam}"
                  f"{'original' if cam else 'Original'} {style} story. {places[c['place']]['short'].rstrip('.')}. {desc} {opening}"
                  f"{c.get('setup', '')} {rule} Characters keep their exact look from the reference images. "
                  f"Every handheld prop stays singular and in the same hand: never a second copy of any object. "
                  f"{timeline}{hold} {voices}{accent_cue} {sound_cue}")
        scene_obj = {
            "type": "video",
            "model": model_label,
            "aspect_ratio": aspect,
            "download_quality": download_quality,
            "max_credits": credits(sec, video_tool, init_res, flow_plan, per_clip_cr) + 3,
            "retries": 1,
            "prompt": " ".join(prompt.split()),
        }
        if use_key:
            scene_obj["first_frame"] = (find(os.path.join(root, "keys"), f"k{c['n']:02d}")
                                        or f"FILL: keyframe of clip {c['n']}")
        else:
            chars = [find(os.path.join(root, "cast"), i) or f"FILL: character sheet of {i}" for i in on]
            pic = find(os.path.join(root, "places"), c["place"]) or f"FILL: place picture of {c['place']}"
            scene_obj["reference_images"] = (chars[:2] + [pic]) if len(chars) >= 2 else (chars + [pic])
            if len(on) > 2:
                scene_obj["reference_images"] = chars[:3]
        if video_tool == "omni-flash":
            scene_obj["resolution"] = init_res
            scene_obj["duration"] = sec
        else:
            # Veo 3.1 - Lite: the Flow composer offered 8 s only when read on 17 Dec 2026 and the Flow server refuses
            # any other length when no length control is shown; 6-8 s slots are generated at 8 s and trimmed
            scene_obj["duration"] = 8
        scenes.append({"save_as": f"clips/c{c['n']:02d}_a", "scene": scene_obj})

    # 4. covers: the start thumbnail (the hook in one picture) and the end thumbnail (the next episode's question).
    #    The art carries no text: make_cover.py draws the title, the episode label and the call to action on it.
    C = E.get("covers", {})
    covers = []
    for which in ("start", "end"):
        k = C.get(which)
        if not k:
            continue
        on = k["on_screen"]
        refs = [find(os.path.join(root, "cast"), i) or f"FILL: portrait of {i}" for i in on][:2]
        who = tie(cast, on, len(refs), people)
        refs.append((find(os.path.join(root, "places"), k["place"]) or f"FILL: place picture of {k['place']}")
                    if video_mode == "reference" else
                    (find(os.path.join(root, "keys"), f"k{place_first[k['place']]:02d}")
                     or f"FILL: keyframe of clip {place_first[k['place']]}"))
        if k.get("layout", "top") == "split":
            room = ("Close-up: the faces fill the middle of the frame. The top sixth of the picture and the bottom "
                    "fifth are calm, with no face in them (sky, ceiling or awning above; clothes or a table below).")
        elif people:  # "top third empty" left a label across a face; this wording gave the room (13 Dec 2026)
            room = ("Seen from a slightly high camera: the people are low in the frame. The whole top 40 percent of "
                    "the picture is empty of people: only a calm, darker background (sky, ceiling or awning), no "
                    "heads, no hats, no hands. Every head, hat included, sits in the lower 60 percent of the picture."
                    + (" The bottom edge is calm too (a table, the floor)." if which == "end" else ""))
        else:
            room = ("The top third of the picture has no character in it: only a calm, darker background (sky, "
                    "ceiling or awning); heads, hats and horns stay below the top third."
                    + (" The bottom edge is calm too (a table, the floor)." if which == "end" else ""))
        alone = (f"Only {cast[on[0]]['name']} in the picture, nobody else." if len(on) == 1 else
                 f"Only these {len(on)} {noun} in the picture, nobody else.")
        if people:  # a photograph, not a poster: poster words bring the glossy face back
            prompt = (f"Vertical cover picture for an original {style} story. {render} "
                      f"{k.get('mood', 'emotional').capitalize()} close-up composition, faces very large, one strong "
                      f"emotion on each face, readable at thumbnail size. {room} {who} {k['art']} Background, softly "
                      f"blurred: {places[k['place']]['short'].rstrip('.')}. Light: "
                      f"{k.get('light', 'soft even light on the faces, the background darker and cooler').rstrip('.')}"
                      f". Rich natural colours, clear contrast between the faces and the darker background. {alone}")
        else:
            prompt = (f"Vertical poster-style cover picture for an original {style} story ({render.rstrip('.')}). "
                      f"{k.get('mood', 'emotional').capitalize()} close-up composition, faces very large and "
                      f"sharp, one strong emotion on each face, readable at thumbnail size. {room} {who} "
                      f"{k['art']} Background, softly blurred: {places[k['place']]['short'].rstrip('.')}. "
                      f"Light: {k.get('light', 'strong warm rim light on the faces, deep cool shadows').rstrip('.')}"
                      f". Saturated colours, high contrast, dramatic cinematic mood. {alone}")
        scene = {"type": "image", "aspect_ratio": aspect, "variants": 2, "max_credits": img_cap,
                 "download_quality": "upscaled", "reference_images": refs,
                 "prompt": prompt + " No text, no letters, no signs, no logo, no watermark."}
        if C.get("model") or image_model:
            scene["model"] = C.get("model") or image_model
        covers.append({"save_as": f"covers/{which}", "scene": scene})

    risky = [c["n"] for c in clips if c.get("risk") or (people and c.get("beat") in RISK_BEATS)]
    for name, data in (("portraits", portraits), ("places", place_pics), ("keyframes", keyframes), ("clips", scenes),
                       ("covers", covers)):
        json.dump(data, open(os.path.join(root, "prompts", f"{name}.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
    with open(os.path.join(root, "prompts", "PROMPTS.md"), "w", encoding="utf-8") as f:
        total_sec = sum(c["seconds"] for c in clips)
        f.write(f"# Prompts: {S['title']}, Episode {S['episode']}\n\n")
        f.write("## Production Settings\n\n")
        f.write(f"- **Language & Dialect (locked):** {lang}\n")
        if accent:
            f.write(f"- **Accent Cue:** {accent}\n")
        f.write(f"- **Character Category:** {cast_kind}\n")
        f.write(f"- **Episode Length:** {total_sec} s across {len(clips)} clips ({[c['seconds'] for c in clips]})\n")
        f.write(f"- **Video Tool:** {model_label} (`video_tool: {video_tool}`, `voice_mode: {voice_mode}`)\n")
        if video_tool == "omni-flash":
            f.write(f"- **Quality Pipeline:** Initial `{init_res}` (360p when available on Omni Flash for 1/3 credits, or 720p) -> download `{download_quality}` (1080p) and enhance to crisp 1080p in `assemble.py`.\n\n")
        else:
            f.write(f"- **Quality Pipeline:** Veo 3.1 - Lite generates fixed 8 s at native 720p (360p is not offered by Veo Lite) -> download `{download_quality}` (1080p) -> trim cleanly in assembly to each clip's 6-8 s beat length for exact {total_sec} s.\n\n")
        f.write("Paste each block into Google Flow as it is. Order: Character References & Portraits -> Voice Prompts -> Keyframes -> Video Clips -> Covers.\n\n")

        f.write("## 1. Character Consistency Prompts (reuse across all 5 episodes)\n\n")
        for cid, c in cast.items():
            f.write(f"### {c['name']} (`{cid}`)\n")
            if c.get("on_screen", True):
                f.write(f"- **Portrait lock (`look`):** {c['look']}\n")
                f.write(f"- **In-scene consistency anchor (`short`):** {c['short']}\n")
                if c.get("video_short"):
                    f.write(f"- **Video continuity clause (`video_short`):** {c['video_short']}\n")
            else:
                f.write("- **Role:** Off-screen narrator (voice-over only)\n")
            f.write("\n")

        f.write("## 2. Voice Prompts (locked language, dialect & character voices)\n\n")
        for cid, c in cast.items():
            f.write(f"### {c['name']} (`{cid}`)\n")
            f.write(f"- **Language / Dialect:** {lang}\n")
            if accent:
                f.write(f"- **Accent Lock:** {accent}\n")
            f.write(f"- **Voice Description:** {c['voice']}\n")
            if c.get("pitch_band"):
                f.write(f"- **Pitch Band:** `{c['pitch_band']}`\n")
            if c.get("tts_voice"):
                f.write(f"- **Gemini TTS Voice (`make_voices.py`):** `{c['tts_voice']}`"
                        + (f" — style: {c['tts_style']}" if c.get("tts_style") else "") + "\n")
            f.write("\n")

        f.write("## 3. Character sheets (image, free; any image tool works: Flow, Antigravity's own, another)\n\n"
                "One sheet per character: the face close-up plus front, side and back. Look at each: same character in "
                "all views, no text. In reference mode these sheets ARE the character in every clip.\n\n")
        for p in portraits:
            f.write(f"### {p['save_as']}\n" + ("Attach as reference: the first portrait.\n"
                                               if p["scene"].get("reference_images") else "")
                    + f"\n```\n{p['scene']['prompt']}\n```\n\n")
        f.write(f"## 4a. Places (image, {aspect}, free): one empty picture per place, nobody in it\n\n")
        for p in place_pics:
            f.write(f"### {p['save_as']}\n\n```\n{p['scene']['prompt']}\n```\n\n")
        f.write(f"## 4b. Keyframes (image, {aspect}, free): only clips that lock a composition\n\n")
        for k in keyframes:
            c = next(x for x in clips if f"keys/k{x['n']:02d}" == k["save_as"])
            att = ", ".join(os.path.basename(r) if os.path.isabs(r) else r.replace("FILL: ", "")
                            for r in k["scene"]["reference_images"])
            f.write(f"### {k['save_as']} (clip {c['n']}, {c['beat']})\nAttach as references, in this order: {att}.\n\n"
                    f"```\n{k['scene']['prompt']}\n```\n\n")
        res_label = init_res if video_tool == "omni-flash" else "720p native (Veo Lite) -> 1080p upscale"
        f.write(f"## 5. Video clips (video, {model_label}, {aspect}, {res_label})\n\n"
                "Reference mode: attach the listed character sheets and place picture as REFERENCE images (Flow's "
                "ingredients), no first frame. Keyframe clips: the keyframe as the FIRST FRAME. For Veo 3.1 - Lite, Flow "
                "generates 8 s natively and `build_edit.py` trims cleanly to the target 6-8 s beat duration.\n\n")
        if risky:
            f.write(f"**Make clip(s) {', '.join(map(str, risky))} first, right after the test clip.** Their lines admit "
                    "or plan a wrong; with a cast of realistic people Flow has refused such lines whatever the "
                    "picture. A refusal costs nothing, and you learn it before paying for the other clips.\n\n")
        for c, s in zip(clips, scenes):
            clip_cr = credits(c["seconds"], video_tool, init_res, flow_plan, per_clip_cr)
            gen_len = s["scene"]["duration"]
            len_note = f"{c['seconds']} s" if gen_len == c["seconds"] else f"{c['seconds']} s target (generate {gen_len} s on Veo Lite, trim cleanly in assembly)"
            f.write(f"### {s['save_as']} (clip {c['n']}, {c['beat']}, {len_note}, about {clip_cr} credits)\n"
                    + (f"First frame: keys/k{c['n']:02d}.\n\n" if s["scene"].get("first_frame") else
                       "References: " + ", ".join(os.path.basename(r) if os.path.isabs(r) else r.replace("FILL: ", "")
                                                   for r in s["scene"]["reference_images"]) + ".\n\n")
                    + f"```\n{s['scene']['prompt']}\n```\n\n")
            if c.get("plan_b"):
                f.write(f"Plan B if Flow refuses this line twice (only with the user's yes; then put it in the row's "
                        f"`line` and build the prompts again): {c['plan_b']}\n\n")
        if covers:
            f.write(f"## 6. Covers (image, {aspect}, free" + (f", model {C['model']}" if C.get("model") else "")
                    + "): the start and end thumbnails\n\nDraw 2 variants of each and keep the one with the biggest "
                    "faces and the calmest space for the title. No text in the art: make_cover.py adds it.\n\n")
            for k in covers:
                att = ", ".join(os.path.basename(r) if os.path.isabs(r) else r.replace("FILL: ", "")
                                for r in k["scene"]["reference_images"])
                f.write(f"### {k['save_as']}\nAttach as references, in this order: {att}.\n\n"
                        f"```\n{k['scene']['prompt']}\n```\n\n")
    missing = sum(1 for s in scenes if s["scene"].get("first_frame", "").startswith("FILL"))
    missing_refs = sorted({r.replace("FILL: ", "") for s in scenes for r in s["scene"].get("reference_images", [])
                           if r.startswith("FILL")})
    if not covers:
        print("no \"covers\" in episode.json: the film will have no thumbnail (references/episode-schema.md)")
    print(f"prompts/: {len(portraits)} character sheets, {len(place_pics)} places, {len(keyframes)} keyframes, {len(scenes)} clips ({model_label}, {init_res} -> 1080p), {len(covers)} covers "
          f"({sum(credits(c['seconds'], video_tool, init_res, flow_plan, per_clip_cr) for c in clips)} credits if each passes first time)")
    sj = os.path.join(root, "spend.json")
    budget = S.get("budget_credits")
    if budget and os.path.exists(sj):
        L = json.load(open(sj, encoding="utf-8"))
        spent = sum(int(e.get("credits", 0)) for e in L.get("entries", []))
        print(f"LEDGER spent {spent} of {budget} credits ({100 * spent / budget:.0f}%)")
        if spent >= 0.8 * budget and not L.get("allow_past_80"):
            print("STOP   80% of the credit limit is spent: queue no clip until the user says yes "
                  "(spend.py <episode.json> allow \"<their words>\")")
    elif not budget:
        print("LIMIT  no series.budget_credits in episode.json: agree the credit limit with the user before any clip")
    if risky:
        print(f"ORDER  make clip(s) {', '.join(map(str, risky))} first, right after the test clip: their lines admit or "
              "plan a wrong, and with realistic people Flow has refused such lines (free when refused). Refused twice: "
              "stop and ask the user about the line (references/human-cast.md).")
    if missing_refs:
        print(f"{len(missing_refs)} reference picture(s) not drawn yet ({', '.join(missing_refs)}): draw them "
              "(cast/<id>, places/<id>), look at each, then run this again before queueing clips.")
    if missing:
        print(f"{missing} clip(s) have no keyframe file yet (keys/kNN.jpeg): draw them in clip order (the first "
              "keyframe of a place is a reference for the later ones there and for the covers), approve them, "
              "then run this again before queueing clips.")


if __name__ == "__main__":
    main()
