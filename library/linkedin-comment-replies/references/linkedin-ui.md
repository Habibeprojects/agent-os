# LinkedIn comment UI quirks

## Contents
- Page structure (2026-10)
- Manual reply recipe (when the helpers break)
- Fixing a broken reply with Edit
- Other quirks

Learned on the Idea Council post (2026-10, 139 threads, ~135 replies).

## Page structure (2026-10)

- Class names are obfuscated (`hv4…`). Don't select by class.
- Each comment, reply included, is a `[componentkey^="replaceableComment_urn:li:comment:"]` element.
  Replies are **siblings** after their parent, not children. Tell them apart by the profile link's
  left edge (replies sit ~40 px further right).
- The author is in the "View more options for <Name>’s comment." button label. Watch for names ending in
  "s" ("Paul K Saunders’ comment.").
- The page scrolls inside `main#workspace`, not the window. More comments load as it reaches the bottom;
  there is no "Load more" button.
- The Reply action is an icon button whose name is only in `aria-label`.
- A thread can hide some replies (Emmanuel's thread showed 1 of 2). A commenter's own "thanks" reply
  means they got the link.
- The number after "1 reaction" is the reaction count, not a reply count.

## Manual reply recipe (when the helpers break)

1. `find` "Reply button under the comment by <Full Name>" → click that ref.
2. `find` "In <Full Name>'s thread only: the newly opened reply textbox (labelled <Full Name>)".
   A stale ref is possible; if the box isn't in that thread, search again.
3. One `browser_batch`: click the textbox ref → `wait` 1 s → `type` the reply → then *check before
   posting*: run a JS step that confirms `document.activeElement.innerText` has the text and link, and
   only then clicks the nearest `Reply` button above the editor (see `submitFor` in `helpers.js`).
   Typing straight into the box, then clicking the blue button unchecked, posted three replies with only
   the @mention (an emoji name, then twice at random).

Enter and Ctrl+Enter only add a newline. Submit with the button.

## Fixing a broken reply with Edit

1. `find` the "View more options for <OWNER>'s comment" button in that thread. The commenter's own "…"
   button names the commenter, so don't use that one.
2. Click it, then click "Edit" (take a screenshot first; "Delete" sits right under it).
3. Click at the end of the text → `ctrl+End` → BackSpace exactly the broken part (keep the mention) →
   `type` the right text → screenshot → click "Save changes" (or run the JS check-then-click).

## Other quirks

- Click by ref, not coordinate, near the reply box: coordinate clicks hit the image or emoji icon.
- A stray click on a timestamp opens `feed/update/...dashCommentUrn...`. Navigate back to the post URL.
- Notifications can steer the tab to a single-comment view between sessions. Check the URL first.
- A `javascript_tool` call times out at 45 s, but the script keeps running in the page; poll for its
  result instead of re-running it.
- After posting, the editor can take a few seconds to clear. Count before re-posting.
- Permission classifier denials happen on single clicks now and then. Retry once if the user'says so;
  otherwise skip and report.
- When the usage window runs out, `find` fails with a 429. Stop and report who is done and who is left;
  an open, empty reply box posts nothing.
