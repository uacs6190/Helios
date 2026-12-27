# Helios

Helios is a finder. Claude searches the internet, reads, checks and decides what is good. Helios keeps the findings and a record of what is in use, so that work with Claude gets faster, better and easier. Installing, testing and building happen in the normal conversation, not here.

This repository holds rules, playbooks and the page. It may be public, so it holds no data: findings are in a private store, and everything about the person is only on their computer.

- Start with `playbooks/start.md`, then open only the playbook for the job: `paste.md` for pasted projects, `research.md`, `brief.md` or `workbench.md`.
- Feedback on Helios always changes this repository, in the same conversation and without being asked again: `playbooks/feedback.md`.
- `python -m helios` shows all commands.
- After a change: `python -m pytest tests`, then `python tools/removal_check.py` when a rule changed.
- A new rule needs a test that fails without it.
- After a change in `helios/` or `playbooks/`: `python tools/pack.py`, then publish the two files it names.
- Python standard library only.

Never put these in any file or commit: names, addresses, machines, folders or other details of a person, what they use, quotes from conversations, who decided what and when, or examples that were only meant as an explanation.
