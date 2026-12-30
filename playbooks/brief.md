# Brief: what happened and what it means

Goal: a newsletter that teaches and leads to better work. Follow `start.md` first.

It is written from the databases, so nothing gets lost between research and reading. If something important is missing there, verify and save it with `research.md` first, then write about it.

## Order

The program checks that all parts are there. Inside each part, items are grouped by domain, and every group has its heading, so that the reader always knows which field of AI an item belongs to. `form brief` shows the domains.

1. **Do this:** at most three things that are worth doing now, each with the time it takes and what it brings. It rests on something tested or on an alert of this brief. It helps the person in their own work: tasks about Helios itself do not belong here, and neither does homework that Claude can do. When nothing is worth doing, say why.
2. **Decide this:** upgrades that wait for a yes. They are private, so they are not part of the stored brief. The page on the own computer shows them, and in the chat they are asked as numbered questions in the order of the overview, so that "1 yes, 2 no" is a full answer.
3. **Danger:** everything harmful in one place: what happens, who is hit, and how to stay clear of it.
4. **Alerts:** short heads-ups, no analysis.
5. **News:** what was released or happened in the last 14 days.
6. **Research and papers:** techniques, studies and best practices.
7. **Skills:** single skills for one job, with their origin and verdict. A collection of skills is a project.
8. **Projects:** repositories and tools, with their verdict.

After that come early signs, one thing to learn, and what changed in the databases.

## Alerts

One or two sentences: what it is, who gets it, until when, what to do. They need no entry in a database.
- `offer`: extra usage, free access or a trial for something we use or could use
- `deadline`: something is switched off, or a decision is due
- `change`: a default or a limit that changes how we work

An update against a danger belongs to the danger part, with what to do.

Give the last day under `until` whenever the source names one. An alert is sent once.

## Choose

For each item ask: what will the reader do or understand differently, and for which kind of work? If there is no answer, leave it out.

- Order by value for everyday work with Claude and for long-term knowledge, not by fame. Few strong items beat many.
- **News** is about new abilities, important releases and events. Say what is possible now that was not possible before.
- **Research, skills and projects** may be older when they are proven and new to us. Practical value counts, not age.
- A part with nothing good stays empty, and `nothing` says what was searched. Never leave a part out because it was not searched.
- **Official facts** about something many people use are the best news: new, documented, and true without conditions. Save them as knowledge of the kind `fact`.
- **Never tell anything twice.** The program compares every item and alert with all earlier briefs, by source, by entry and by text. A known subject comes back only when there is something new, and `new` says what we did not know then.
- **Tell a story once.** Findings with the same message become one item that names all of them, with the best proof.
- Leave out: things that stayed the same, small differences in price or score, small product updates, marketing, funding, opinions without evidence, and anything an earlier brief already had.

## Write each item

The brief is stored outside the person's computer. It says nothing about what they use, own, decided or are working on.

1. **What happened:** the original source, in plain words. For research: the technique, compared with what, and how large the gain is. For a project or a skill: what it does and what was found in it.
2. **Why it matters:** what became faster, better or easier, measured by whom, and the limits.
3. **For us:** which kind of work it helps, and how: faster, better or easier. `action` says use, try, watch or know.
4. **Label:** `confirmed` when someone without ties to the makers showed it. `official` for a plain fact that the maker documents: a release, an ability, a limit, a date. `company claim` for every promise of speed, savings or quality that only the maker measured.

5. **Words and numbers:** use plain words. A technical word that stays is explained under `terms`. A number needs its scale: from what to what, or compared with what. Something to watch gets two sentences, not five.
6. **Maker:** the company, lab or person behind it, with its kind. For an alert, `from` names the sender.

Unproven but interesting things go to the footnotes: a few sentences each.
`learn` explains one idea from this edition well enough to use it.

## Check and store

`python3 -m helios form brief`, then `python3 -m helios save brief FILE known.txt`. Store it in `briefs` under its date. Then write the local copy: `start.md`.

Then send it in the chat in the same order: a summary that can be read in 30 seconds, what to do, what to decide, dangers, alerts, then the four parts with a heading for each domain and links.
