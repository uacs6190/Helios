# Brief: what happened and what it means

Goal: a newsletter that teaches and leads to better work. Follow `start.md` first.

It is written from the databases, so nothing gets lost between research and reading. If something important from the last days is missing there, verify and save it with `research.md` first, then write about it.

## Choose

- Everything saved or changed since the last brief, and important events in AI from these days.
- Order by value for our system and for long-term knowledge, not by fame.
- Few strong items beat many. No filler when little happened.
- Leave out: marketing, small product updates, funding, opinions without evidence, and anything an earlier brief already had.
- Old and still excellent is welcome when it is new to us. Say so under `late`.

## Write each item

1. **What happened:** the original source, in plain words. Explain new terms briefly.
2. **Why it matters:** what became faster, better or easier, by how much, measured by whom.
3. **For us:** use it, try it, watch it or ignore it, and where it would fit in our system.
4. **Label:** `confirmed` when someone without ties to the makers showed it, otherwise `company claim`.

Unproven but interesting things go to the footnotes: a few sentences each.
`learn` explains one idea from this edition well enough to use it.
`changes` lists what was added, replaced or dropped in the databases.

## Check and store

`python3 -m scout form brief`, then `python3 -m scout save brief FILE known.txt`. It refuses old news, repeated sources, and items that are not saved in a database. Store it in `briefs` under its date.

Then send the brief in the chat: a summary that can be read in 30 seconds, then the items grouped by topic with links, footnotes, and the upgrades that wait for a decision.
