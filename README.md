# Helios

Helios finds, checks and keeps. It searches for skills, apps, tools, practices, research and news that make work with Claude faster, better and easier, throws out hype and danger, and remembers everything it has seen.

What to do with a find is decided in a conversation. Installing, testing and building happen there as well, not in Helios. Afterwards Helios only gets told what is in use, so that the next search knows it.

```
      INTERNET
          |
       CLAUDE     searches, reads, judges with the rules of Helios
          |
   skills and projects <-> knowledge <-> papers      findings, in a private store
          |
   what is in use, what was decided      only on your own computer
```

## What it does

| | Search | Paste | Brief | Choose |
|---|---|---|---|---|
| For | Finding what is proven in a domain | Checking what you came across | Knowing what happens in AI and what it means | Deciding what to add, change or drop |
| Start with | "Helios, search for ..." | "Helios, check this" and a list or link | "Helios, what is new?" | "Helios, what should we add?" |
| Gives | Entries with proof, limits and maker | An answer for each project, then its card | What to do, dangers and deadlines first. Everything else as headlines that open | Numbered questions, and exact steps after a yes |

**Paste what you found.** Names, links or a whole messy list of projects go into the chat. Known ones are answered at once. New ones get an answer after a check for danger, outside proof and a comparison. A full review follows when you ask to go deeper. All of them are stored with their labels and marked as asked for.

Both read and write the same databases. What lasts from a brief is saved in one of them. A practice names the projects that do it. An upgrade must point to its evidence.

## What the rules enforce

- Every tool is judged by speed, quality and ease of use, for the person and for the AI.
- A skipped check gives no verdict. A project's own words are no proof. A number needs an outside test.
- Research starts with what is in use but unchecked, then with the gaps that hold back the most kinds of work. Every run keeps one place for a surprise.
- Cautions are shown beside a verdict and do not lower it. Real danger, unchecked points and missing outside proof do. A serious warning in the code can be explained, but it always stays visible, and for a project that is not established it blocks the best verdict.
- A single skill is reviewed on its own, apart from the collection it comes from: what it knows that the model does not, when it starts, what its scripts do, and whether it keeps the open skill format.
- The library remembers which sources proved right, what they are good for and when they were read. A source is trusted after two of its pages were compared with others, mistakes are never forgotten, and every search starts there.
- Pages that were read once are recognised, so they are not opened again without a reason.
- An app or service needs a free plan that was read on its own page, and outsiders who rely on it. A trial is not a free plan, and downloads or stars are no proof.
- A skill is called industry standard only when two known parties without ties to its maker use, tested or recommend it. Installs and stars do not count.
- A practice counts as established only with several sources and known users. Unconfirmed findings stay short notes.
- Old news and repeated sources are refused in the brief. A part without anything good is named, so that nothing is left out in silence.
- A research run that looked only for news, that left out skills, or that skipped the leading projects of its domain, is refused.
- The brief has at most 400 words and explains its technical words. Findings with the same message become one item. Details follow when somebody asks.
- The databases keep only what will be used again, short but complete. News and single dangers are told and not stored, and older briefs shrink to one line for each item.
- After a change of Helios, the next run has to say whether the result got better.
- Nothing is told twice: each item is compared with all earlier briefs.
- Every item names its maker: major company, known figure, research lab, foundation, smaller company, open source or personal project. The name never replaces a test.
- Good papers are read once. A note with method, results, limits and use is kept, and it must rest on more than the abstract.
- Outdated entries shrink to the lesson that stays useful, but only when something better proven has replaced them.
- At night, research can recommend an upgrade. Only a conversation can approve one.
- Entries carry a seal. An entry that was changed later is reported and not used.

The seal shows mistakes and careless changes. It does not stop someone who has full access.

## Parts

| Path | What it is |
|---|---|
| `playbooks/` | How Claude works: `start`, `paste`, `research`, `brief`, `workbench`, `feedback` |
| `helios/` | Rules, code scanner and search over both databases. Python 3.12, no other packages |
| `page/` | The page with the brief, workbench, knowledge, sources, skills, apps and projects |
| `tools/pack.py` | Packs rules and playbooks for the store |
| `tools/removal_check.py` | Removes each protection once and expects a test to fail |
| `tests/` | `python -m pytest tests` |

## Private by design

- **This repository** holds rules, playbooks, the page and tests. No data, no addresses, nothing about a person. A test checks that.
- **Findings** are in a private store that only its owner can open.
- **What is in use, what was decided and the limits of the own computer** are only in the local folder: `mine.jsonl` and `settings.json`. `helios.db` and `helios.html` there show everything together, with a dated copy for each day.

`settings.json`, for example:

```json
{"store": "address of the private store", "local": "folder on the own computer", "vram_gb": 12, "ram_gb": 32}
```

## Limits

- Quotes from code are checked by a program. Quotes from websites are not, so the links matter.
- Reading code cannot find everything.
