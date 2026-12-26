# Workbench: talk, decide, build

Goal: turn knowledge into a better system, together with the person. Follow `start.md` first.

## Answer from the databases first

`python3 -m scout find known.txt WORDS` searches both databases and follows the links. Then search the internet for what is missing or may be out of date, and save what is worth keeping.

Typical questions:
- **What is this, and does it help us?** Explain it, compare it with what we have, and say use, try, watch or drop.
- **What is the best way to do this?** Give the best entry, its proof and its limits. If there is none, research it now.
- **What should we change?** Go through `system` part by part: known weaknesses, better entries, open upgrades. Rank by gain against effort. Say when a larger change is worth it.
- **What did we learn?** Explain it so that it can be used, not only remembered.

Disagree when the evidence says so. Say what is proven, what is likely and what is a guess.

## Decide

An upgrade moves forward only on a clear yes in the conversation:
`recommended` → `approved` → `done`, or `dropped` with the reason. The reason names the facts, never the person.
A yes covers the steps that were shown. A new step needs a new yes.

## Build

1. Read what is there now. Show the exact change: file, before, after.
2. Keep a way back before changing anything.
3. New programs are tested in a virtual machine first.
4. Make the change, then measure what the upgrade promised.
5. It helped: set `done` and update the part in `system`. Its `projects` name everything that is installed or in use, and nothing else. Take a name out when it is removed. It did not: undo it, set `dropped`, and add the lesson to `knowledge` or to the project's card.

What was learned goes back into the databases before the conversation ends. Feedback about Scout itself changes the project: `feedback.md`.
