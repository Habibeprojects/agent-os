# LinkedIn composer: what works and what silently fails

Verified on the user's account: 19 Oct 2026 (video film), 21 Oct (video, re-encode), 19 Nov (GIF, Mac Chrome).

## Contents
- Opening the composer
- Media
- Text
- Tags
- After Post
- Traps seen

## Opening the composer
- Feed `https://www.linkedin.com/feed/`. Install `scripts/composer.js` (one javascript call) and run
  `LI.catchFileInputs()` before clicking a media button, so the native file dialog never opens.
- "Photo" takes images and GIFs (`accept` includes image/gif). "Video" takes MP4. Click the button with the
  computer tool, then `find` the file input (it shows as a button of type file) and `file_upload` to its ref.

## Media
- GIF: uploads as a photo and autoplays in the feed (checked live on 19 Nov with three zooms 2-3 s apart).
- Video: keep the upload copy at 3 MB or less if possible. A 6.8 MB file lost the connection mid-upload; a 2.3 MB
  re-encode (crf 27) went through. The upload tool refuses 10 MB or more per call.
- Alt text (photo editor, "ALT" button): the computer tool's typing dropped letters in this textarea. Set it with
  `LI.setTextarea(text)` and read it back. Then "Add", then "Next".
- Video thumbnail: in the video editor the image icon opens "Video thumbnail", which already holds an
  `input[type=file][accept="image/*"]`; give it an id, make it visible, `find` it, `file_upload` the cover, Back, Next.

## Text
- The editor is TipTap/ProseMirror. Typing after a click lower in the box landed nowhere once; pasting is reliable.
- One paste turns each line into a paragraph and drops blank lines. So: `LI.setBlocks(blocks)`, paste block 0, press
  Enter twice (computer key action), paste the next block, and so on. `LI.verify()` must return `match: true`.
- The last line can be hidden below the fold of the composer; trust `LI.verify()`, not the screenshot.

## Tags
- Type "@" plus most of the name, wait 2 s, read the dropdown, click the right entry (check the headline: two people
  can share a name). Company pages show as "Company · <industry>". A typed "@name" that was not picked is not a tag.
- Verify: the editor holds a `span[data-type="mention"]` per tag.

## After Post
- Keep the tab open until "Uploading… N%" and "Processing…" end with "Post successful · View post".
- A "Promote this post" boost offer opens: "No thanks" (a boost is spending).
- "View post" gives the URL `https://www.linkedin.com/feed/update/urn:li:activity:<id>/`.
- First comment: focus the comment box (`find` "comment text editor"), `LI.pasteComment(text)`, click the
  "Comment" button. In comments, Enter may submit: use Shift+Enter for line breaks.

## Traps seen
- A hover card left open sits above everything and turned a click into a profile visit: move the mouse to an empty
  spot before clicking.
- The page shows a "Post successful" toast for a while; its "View post" link is the easiest way to the post.
- Personal endorsements of a client's product need a disclosure line in the text; this account has no "Brand
  partnership" toggle.
