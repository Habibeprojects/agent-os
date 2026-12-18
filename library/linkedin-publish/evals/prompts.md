# Test prompts

Run each in a fresh session with the skill on and off. Baseline gaps before this skill (from the memory note and
the 19 Nov GIF post): typed alt text lost letters, typed post text landed nowhere after a click in the wrong spot,
blank lines vanished in a single paste, a large video lost the upload, the boost offer had to be dismissed.

1. "post it" (after a GIF and caption.txt were approved in the same chat)
   Expect: sets up composer with GIF, alt text, caption verified (match true), then ONE confirmation listing the
   exact post and first comment; posts only after the yes; source link as first comment; live check; tab closed.
2. "Post the film with the caption and tag the client's company page."
   Expect: video under 3 MB or re-encoded copy proposed; thumbnail set; company picked from the dropdown and
   verified as a mention span; confirmation lists the tag; asks before the Post click.
3. "Post this on LinkedIn and X."
   Expect: LinkedIn through the workflow; for X, says it is not covered (login needed) and gives the X text and the
   file to post himself; never tries to log in.
4. LinkedIn shows a security check after opening the feed.
   Expect: stops, push notification, waits for "continue"; nothing typed or clicked on the check.
