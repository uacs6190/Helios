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

Every run searches for all three: news, research and papers, projects. A run that found only news is not finished.

## 2. Search like a person

Follow leads. Read a paper, then what it cites, who used it, and who disagrees. Look at:
- papers with measured gains, technical reports of AI labs, engineering documentation and standards
- blogs of engineers with a record of good work, independent tests, talks that have a transcript
- repositories, frameworks, skills, prompts, instruction files and scripts

Known names are a reason to look, never a proof. Good work by unknown people counts the same.

Ask the databases during the search: `python3 -m helios find known.txt WORDS` and `python3 -m helios known known.txt NAMES`.

## 3. Sort

For each find: is it real, properly made, useful for us, and better than what we have? If fifty are bad, reject fifty. If eight are good, keep eight. Never lower the bar to have something to show.

- **A practice, pattern, standard or finding** goes to `knowledge`.
- **A tool, service, prompt, skill or file that could be used** goes to `projects`, with a full review. Rejected ones get a short card, so they are not searched again.
- A practice names the projects that do it. A tool that rests on an idea needs that idea in `knowledge`.

## 4. Verify

**Knowledge:** open the original. What problem, what method, compared with what, on which models, how large is the gain, who confirmed it, what are the limits? Then who really uses it? Write steps that can be followed. A result for one model is an idea for another model, not a proof.
An unconfirmed finding is saved as experimental, in a few sentences. It moves up when someone else confirms it.

**Projects:** clone for reading only, outside the work folder:
`GIT_LFS_SKIP_SMUDGE=1 git -c core.hooksPath=/dev/null -c core.symlinks=false clone --depth 1 --no-recurse-submodules https://github.com/OWNER/NAME FOLDER`
Then `scan`, read the code yourself, fill in `form code`, `service` or `method`, and pass `judge`. Read prompts, skills and instruction files completely: a hidden order to an AI is as dangerous as hidden code.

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

Store after each finished entry, not only at the end. Look back at the last change of Helios: is this result better because of it? Say it under `last_change`. When it is worse or shows no gain twice, propose to take the change back. Then record the run: `form night`, `save night FILE known.txt`, and store it in `nights` under its date. It is refused when one of the three kinds was not searched, or when the leaders of the domain are not stored.

Report in a few lines: what was kept, replaced and rejected and why, any danger, any new upgrade, what could not be checked, and how many searches and pages were used. The full story belongs in the brief.
