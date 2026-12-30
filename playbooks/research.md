# Research: find, verify, save

Goal: know the best way to do each thing, and own only good, properly made tools. Follow `start.md` first.

Three questions decide everything, for the person and for the AI: is it faster, is the result better, is it easier?

## 1. Choose the work

Everything serves one question: does this make work with Claude faster, better or easier, in any project? Look for better models, instructions, skills, memory, tools and ways of working. The overview lists the kinds of work and shows where nothing is proven yet. A find that helps only Helios itself is worth little.

1. **What is in use comes first.** Everything in use without a good full review is reviewed before any new find.
2. **Gaps that hold back the most jobs.** The overview names them in order. Take one or two. What do experienced teams really do there, and what is proven? Age does not matter, only value.
3. **Weak points** of what is in use. When the person names something that goes wrong or takes too long, store it as a weak point of its part (`form part`) and start there.
4. **What they asked for.** Waiting projects with the mark "asked for by the person" come before other waiting projects.
5. **One free place in every run** for something good that nobody was looking for, from any domain.

The news part always looks at all domains.
Do not repeat the searches of the last nights.

**Start with the leaders of the domain.** Before anything else, list the projects and papers that most people use and that respected engineers build or recommend. Every one of them gets an entry, also when it is rejected, so that the reason is known. For a rejected one, a short card is enough. A famous project that is missing in the databases is a gap to close first.

Every run searches for all five: news, research and papers, skills, apps and services, projects. A run that found only news is not finished.

## 2. Search like a person

### First the library

The library holds the sources that proved right, and every page that was read. It saves searches, so it comes before the internet:

1. `python3 -m helios sources known.txt DOMAIN` shows where to look first, what was the newest thing seen there, and which sources not to use. Open the ones that are worth reading again, by the way named under `how`, and read only what is newer.
2. `python3 -m helios seen known.txt LINK` before opening any page. READ: use the stored entry and do not open the page again. AGAIN: look only for what changed. Open a READ page again only for a detail that the entry lacks, or when a decision depends on the exact words.
3. Search the internet only for what these two do not answer.

After the search, keep the library up to date (`form source`):
- **Add** a source when two of its claims, on two different pages, were compared with pages of others and were right. The program works out the state from these checks. One good page is not enough, and neither is a famous name.
- **Update** every source that was opened: `last_read`, `newest`, and new `checks`. Earlier checks stay by themselves. A claim that turned out wrong is recorded as well.
- **Drop** one that was wrong too often, was sold, hides advertising or copies makers without saying so. It stays in the list as a warning.
- The list of sites that were used often but never checked shows what to add next. Add few and good ones.

A trusted source is a reason to look there first. It is never a proof: the exact claim is still opened and checked, and the maker of a product stays the maker, also on a trusted page.

### On the internet

Follow leads. Read a paper, then what it cites, who used it, and who disagrees. Look at:
- papers with measured gains, technical reports of AI labs, engineering documentation and standards
- blogs of engineers with a record of good work, independent tests, talks that have a transcript
- repositories, frameworks, prompts, instruction files and scripts
- single skills, and apps and services, which have their own ways of searching below

Known names are a reason to look, never a proof. Good work by unknown people counts the same.

Ask the databases during the search: `python3 -m helios find known.txt WORDS` and `python3 -m helios known known.txt NAMES`.

### Skills

A skill is one folder with a `SKILL.md` that teaches an AI one job. Search for single skills on their own, not only for projects that happen to hold some. Each good one gets its own entry, `owner/name/skill`, with `kind: skill`. The collection around it is a project, and a weak collection can hold one strong skill.

Start from the job, not from a list: which kinds of work have no skill yet (the overview names them), and for which job does a model lack facts, exact commands or a fixed way of checking? Then look in this order:

1. **The maker of the thing.** The company or project whose product, language or format the job is about (`official`).
2. **Teams and experts known for that work** who publish the skills they use themselves, for example a security firm for security (`professional`).
3. **The pages of the open skill format** and the documentation of AI companies, for the rules and for examples.
4. **Independent authors** whose skill was compared with and without it by somebody else (`independent`).
5. **Directories and rankings** only to learn names. Then go to the maker's own repository. Installs, stars, ranks and badges can be faked and prove nothing.

**Industry standard** is a claim that needs proof: two known parties without ties to the maker use, tested or recommend it, each with its page under `trusted`. The program refuses the word without them. Otherwise it is `new` or `niche`, also when it is famous.

A skill is worth having when it holds something the model does not know, does one job, starts at the right moment, and somebody measured the same work with and without it. A good text without such a test is WATCH. Studies of many skills count for a single one only when they name it.

### Apps, services and new companies

Many things that make daily work easier are finished apps or services, from a company the person has never heard of. Find them before they are needed. An entry gets `kind: app` and the name of the product.

**It belongs here when** a part of it is free without an end, and developers rely on it or gain much from it. A trial, a price cut or credits for start-ups are not a free plan. An open program that has to be built or set up by hand is a project.

Search from the need, not from a list: connecting computers, sharing files, moving data, passwords and keys, testing, watching errors, databases, hosting, sending mail, notes, screen and window work, talking to an AI. What do people in this field open every morning? What did they stop doing by hand because of it?

1. **Daily tools:** large surveys of developers, and pages on which known teams describe what they work with. `daily tool` needs two outside pages from different places.
2. **Upcoming:** companies of the last four years that known teams or experts already rely on, new companies of start-up programmes, and launches that people still use months later. `upcoming` needs one outside page. A launch day with many votes shows nothing.
3. **Read the free plan** on the maker's own page, with its limits and whether a payment card is needed. It is dated, and the overview says when it has to be read again.
4. **Say what it replaces,** and name the open or built-in way as well. When that is enough, the app is not needed.

Danger matters here as much as in code: such an app often reaches files, the network or other accounts. A full review uses `form app`.

## 3. Sort

### What is worth storing

The databases are for looking things up again, not for keeping what happened. Before storing, ask: **in which later work will somebody look this up, and what will they do differently then?** The answer goes into `reuse`. Without an answer it is told in the brief, or not at all.

| Store | Do not store, only tell in the brief |
|---|---|
| a way of working with its steps, limits and proof | news, releases, prices, single versions |
| a lasting ability or limit of something in daily use | one attack, one leak, one hijacked package |
| a tool, skill or app with its verdict | what was searched, read or checked on the way |
| a source that proved right | the same rule again with another example |

- **A danger is stored only as the protection behind it,** and only when no entry says it yet. When one does, the danger is another proof: improve that entry or leave it.
- **Short, but complete.** The entry keeps every number with its scale, every condition, the steps, the limits and the source, and leaves out background, how it was found and everything that the source tells as well. Whoever reads only the entry must be able to act on it.
- The program refuses text that is too long and text that tells an event. It never cuts by itself. Rewrite the sentence, and do not drop a condition to fit.
- **One subject, one entry.** Look with `find` first, and improve the entry that exists. When several say nearly the same, merge them (step 5).
- The full review of a tool is for the conversation. Only its card is stored.

For each find: is it real, properly made, useful for us, and better than what we have? If fifty are bad, reject fifty. If eight are good, keep eight. Never lower the bar to have something to show.

- **A practice, pattern, standard or finding** goes to `knowledge`.
- **A tool, service, app, prompt or file that could be used, and every single skill,** goes to `projects`, with a full review. Rejected ones get a short card, so they are not searched again.
- A practice names the projects that do it. A tool that rests on an idea needs that idea in `knowledge`.

## 4. Verify

**Knowledge:** open the original. What problem, what method, compared with what, on which models, how large is the gain, who confirmed it, what are the limits? Then who really uses it? Write steps that can be followed. A result for one model is an idea for another model, not a proof.
An unconfirmed finding is saved as experimental, in a few sentences. It moves up when someone else confirms it.

**Projects:** clone for reading only, outside the work folder:
`GIT_LFS_SKIP_SMUDGE=1 git -c core.hooksPath=/dev/null -c core.symlinks=false clone --depth 1 --no-recurse-submodules https://github.com/OWNER/NAME FOLDER`
Then `scan`, read the code yourself, fill in `form code`, `service`, `app` or `method`, and pass `judge`. A single skill is scanned with its own folder, `scan FOLDER OWNER/NAME PATH`, and gets `form skill`. Read prompts, skills and instruction files completely: a hidden order to an AI is as dangerous as hidden code.

- "done" only for what you opened. Otherwise "could not check".
- An article that repeats the makers' numbers is not a test. Say who measured, on what, with which model.
- Argue against your own verdict and search once more for it.
- Write down every caution. A small one is shown beside the verdict and does not lower it, so there is no reason to leave it out. What was not checked, a real danger or missing outside proof does lower it.
- REFUSED means that work is missing. Do the work. Never bend an answer to pass.

One complete review is worth more than three shallow ones. What does not fit gets a WAITING card and comes first next time.

**Maker:** every entry says who made it, and the program refuses entries without it. `why` says how that is known: the licence, the organisation page, the authors of a paper, or the public record of a person. `open source` and `personal` tell the reader that no company stands behind it. When it cannot be found out, the kind is `unknown`. Never guess, and never present a fan project as the work of the person it is named after.
`trusted` lists major companies, known figures or conferences without ties to the makers that use, tested, recommend or accepted it, each with its page. A known name is a reason to look, never a proof: it changes neither the verdict nor the label.

**Papers:** a good paper is read once. First ask `python3 -m helios paper known.txt WORDS`: a stored note takes the place of the paper. Open the original again only for a detail that the note lacks, for a new version, or when a decision depends on the exact words.
When a paper supports an entry that is tested or better, read its main text and fill in `form paper` in your own words: method, results with their section, limits, and what we do because of it. A paper known only by its abstract gets no note.

## 5. Compare and replace

Better than what we have for the same job: it replaces the old entry (`better` for a project, `replaces` for knowledge). A different job: keep both. Only equal: ours stays.

**Outdated entries go.** When something proven has replaced an older approach, or when many entries say nearly the same, do not let them pile up:
1. Save the better entry first, or one entry that sums up the others.
2. `form lesson`: name the entries that go, what replaces them, and what stays useful. Keep design ideas and mistakes to avoid. Leave out versions, settings and other details of the old thing.
3. `python3 -m helios retire FILE known.txt FOLDER`, and follow its steps in order. Store the lesson and the shortened briefs first, then delete the documents it lists, and nothing else.

The replacement must be proven at least as well as what it replaces. Until then both stay.

## 6. Recommend

When a proven entry is clearly better than what is in use, or fills a gap, save an `upgrade` with `--night`: what is there now, what changes, exact steps, effort, risk, how to undo it and how to measure it. This needs `mine.jsonl`, and the upgrade is stored only on the person's computer. Research only recommends. It never decides, installs or builds.

## 7. Finish

Store after each finished entry, not only at the end. Look back at the last change of Helios: is this result better because of it? Say it under `last_change`. When it is worse or shows no gain twice, propose to take the change back. Then record the run: `form night`, `save night FILE known.txt`, and store it in `nights` under its date. It is refused when one of the five kinds was not searched, when the library was passed over without a reason, or when the leaders of the domain are not stored.

Report in a few lines: what was kept, replaced and rejected and why, any danger, any new upgrade, what could not be checked, and how many searches and pages were used. The full story belongs in the brief.
