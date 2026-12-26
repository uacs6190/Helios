# Scout

Claude searches the internet, reads and decides. This repository holds what it works with: rules, playbooks and the page. The data lives in the databases, not here.

- Start with `playbooks/start.md`, then open only the playbook for the job: `research.md`, `brief.md`, `workbench.md`, or `paste.md` when the person pastes projects.
- Feedback on Scout always changes this repository, in the same conversation and without being asked again: `playbooks/feedback.md`.
- `python -m scout` shows all commands.
- After a change: `python -m pytest tests`, then `python tools/removal_check.py` when a rule changed.
- A new rule needs a test that fails without it.
- After a change in `scout/` or `playbooks/`: `python tools/pack.py`, then publish the two files it names.
- Python standard library only.

Never put these in any file: names or details of a person, quotes from conversations, who decided what and when, or examples that were only meant as an explanation.
