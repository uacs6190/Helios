# Scout

A research system for building better AI systems. It keeps you informed, and it turns what it finds into improvements.

Claude is in the middle. It searches the internet freely, reads, compares and decides. This project gives it a memory, tools and rules.

```
      INTERNET                YOU
          \                  /
                 CLAUDE
                   |
   projects  <-> knowledge        what we use or rejected, and what is known to work
   our system <-> upgrades        what we have, and what could be better
   rules and scanner              what keeps it honest
```

## Two sides, one base

| | Brief | Workbench |
|---|---|---|
| For | Knowing what happens in AI and what it means | Deciding what to use, change or drop |
| How | A newsletter every few days | A conversation at any time |
| Order | Alerts, news, research and papers, projects. Grouped by domain of AI | By question |
| Result | Items that are saved in the databases | Upgrades with exact steps, built after a yes |

Both read and write the same databases. A brief item must be saved in one of them. A practice names the projects that do it. An upgrade must point to its evidence.

## What the rules enforce

- Every tool is judged by speed, quality and ease of use, for the person and for the AI.
- A skipped check gives no verdict. A project's own words are no proof. A number needs an outside test.
- A serious warning in the code can be explained, but not removed.
- A practice counts as established only with several sources and known users. Unconfirmed findings stay short notes.
- Old news, repeated sources and unsaved items are refused in the brief. An empty part needs a reason.
- A research run that looked only for news, or that skipped the leading projects of its domain, is refused.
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
| `playbooks/` | How Claude works: `start`, `research`, `brief`, `workbench`, `feedback` |
| `scout/` | Rules, code scanner and search over both databases. Python 3.12, no other packages |
| `page/` | The page with the brief, workbench, knowledge and projects |
| `tools/pack.py` | Packs rules and playbooks for the store |
| `tools/removal_check.py` | Removes each protection once and expects a test to fail |
| `tests/` | `python -m pytest tests` |

The data is not in this repository. It lives in the store named in `config.json`, with a full copy in one local SQLite file and all briefs as text.

## Limits

- Quotes from code are checked by a program. Quotes from websites are not, so the links matter.
- Reading code cannot find everything. A new program is tested in a virtual machine before use.
