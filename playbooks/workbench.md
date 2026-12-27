# Workbench: choose together

Goal: decide what is worth adding, changing or dropping. Follow `start.md` first, with `mine.jsonl` from the computer.

Helios finds, checks and remembers. It does not build. Installing, testing and changing things happens in the normal conversation with Claude.

## Answer from the databases first

`python3 -m helios find known.txt WORDS` searches both databases and follows the links, and `kit known.txt JOB` shows everything found for a kind of work. Then search the internet for what is missing or may be out of date, and save what is worth keeping.

Typical questions:
- **What is this, and does it help us?** Explain it, compare it with what we have, and say use, try, watch or drop.
- **What is the best way to do this?** Give the best entry, its proof and its limits. If there is none, search for it now.
- **What should we add or change?** Compare what is in use, part by part, with what was found. Rank by gain against effort. Say when a larger change is worth it.
- **What did we learn?** Explain it so that it can be used, not only remembered.

Disagree when the evidence says so. Say what is proven, what is likely and what is a guess.

## Decide

Ask open decisions by number, in the order of the overview. Before a larger change, talk first: what is it for, what is part of it, what does a good result look like?
An upgrade moves forward only on a clear yes in the conversation: `recommended` → `approved` → `done`, or `dropped` with the reason. The reason names the facts, never the person.

## Hand over, then record

After a yes, give the exact steps, the risk and the way back to the conversation in which it is carried out. There it is reviewed, installed and tested.

Afterwards Helios only gets the result: `save upgrade` with `done` or `dropped`, and `save part` with what is in use now. `projects` names everything that is in use and nothing else. Take a name out when it is no longer used. What was learned about a tool or practice in general goes into its card or into `knowledge`, without a word about the person or their setup.
