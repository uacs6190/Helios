# Paste: projects the person found

Goal: the person drops names, links or a messy list, and gets a clear answer for each one. Everything ends up in the database with its labels. Follow `start.md` first.

## 1. Sort

Put the text into a file, exactly as it came, and run `python3 -m helios intake list.txt known.txt out`. For a picture, write down every name and address in it.

- **KNOWN:** answer at once from the database. Look again only when the entry is a quick look, or something has changed since. Store the cards from `out`: they mark that the person asked for this project.
- **NEW:** goes to step 2.
- **PAPER:** needs no talk. Read it, and store the finding or the reading note (`research.md`).
- **LOOK UP FIRST:** only words. Find the original and its real address. When several projects have that name, take the one that fits what the person said, and say which one it is. When nothing certain is found, say so and do not guess.
- **PAGE THAT MAY NAME PROJECTS:** a video, a post or an article. Find out which projects it shows, from its description, transcript or text, and add them to the list. When it cannot be read, say so and ask for the names.

Words that are clearly no project are left out.

## 2. Quick look, then answer at once

The person waits for the answer, not for the bookkeeping. Send the known ones right after sorting. Look at the new ones, best first, and answer each as soon as its search for danger is done. Storing comes after the answer.

Open the project's own page and its README. For a single skill, read its `SKILL.md` and the files beside it at the maker's own page, not in a directory, and fill in `kind` and `origin` on its card. For an app or service, read what is free on the maker's own page and fill in `kind: app` with `app`. Then search for:

1. **Danger:** reports of malware, leaks, a changed owner, copies of a known name.
2. **Proof:** who outside the makers tested it, and with what result.
3. **Comparison:** `find` what we have for the same job, and think of the simplest known way.

Also find the maker, the licence and whether it is still maintained. Fill in `form card` with `suggested: true` and all three answers under `quick`. PASSED when it is clearly not for us, with the reason. WAITING when it deserves a full review.
How popular it is, or who talked about it, is no proof.

The answer has a few lines for each project, best first:

- name, maker and what it does, in plain words
- **worth a full review**, **not for us** or **dangerous**. "Use it" is never said after a quick look
- real or hype: what is proven and by whom
- for which kind of work it would help, and what it is better or worse than

## 3. Store

Store each card and then write the local copy (`start.md`).

## 4. Go deeper only when asked

End with the one that is most worth the time and offer its full review as a numbered choice. The full review of `research.md` starts when the person says so. One that looks dangerous and is popular is worth reviewing without being asked, as a warning for later.

Nothing is installed: a project that should be built in becomes an upgrade and waits for a yes (`workbench.md`).
