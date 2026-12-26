# Paste: projects the person found

Goal: the person drops names, links or a messy list, and gets a clear answer for each one. Everything ends up in the database with its labels. Follow `start.md` first.

## 1. Sort

Put the text into a file, exactly as it came, and run `python3 -m scout intake list.txt known.txt out`. For a picture, write down every name and address in it.

- **KNOWN:** answer at once from the database. Look again only when the entry is a quick look, or something has changed since. Store the cards from `out`: they mark that the person asked for this project.
- **NEW:** goes to step 2.
- **LOOK UP FIRST:** only words. Find the original and its real address. When several projects have that name, take the one that fits what the person said, and say which one it is. When nothing certain is found, say so and do not guess.
- **PAGE THAT MAY NAME PROJECTS:** a video, a post or an article. Find out which projects it shows, from its description, transcript or text, and add them to the list. When it cannot be read, say so and ask for the names.

Words that are clearly no project are left out.

## 2. Quick look at every new one

Do all of them before going deep into one, so that every project gets an answer. Open the project's own page and its README. Then search for:

1. **Danger:** reports of malware, leaks, a changed owner, copies of a known name.
2. **Proof:** who outside the makers tested it, and with what result.
3. **Comparison:** `find` what we have for the same job, and think of the simplest known way.

Also find the maker, the licence and whether it is still maintained. Fill in `form card` with `suggested: true` and all three answers under `quick`. PASSED when it is clearly not for us, with the reason. WAITING when it deserves a full review.
How popular it is, or who talked about it, is no proof.

## 3. Full review of the best

Take the ones that could really improve our system, best first, and one that looks dangerous when others might fall for it. Do the full review of `research.md`. For a long list, two or three in one session. Say which ones still wait.

## 4. Store and answer

Store after each project, not at the end, and then write the local copy (`start.md`). Answer in the chat, best first, a few lines for each:

- name, maker and what it does, in plain words
- the result: worth it, watch, waiting for a full review, not for us, or dangerous
- real or hype: what is proven and by whom
- where it would fit in our system, and what it is better or worse than

End with the one that is most worth the time, if there is one. Nothing is installed: a project that should be built in becomes an upgrade and waits for a yes (`workbench.md`).
