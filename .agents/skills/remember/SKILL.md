---
name: remember
description: Use when explicitly asked to remember, update or forget a reviewed fact across Codex, OmO or devices in the private agent-memory repository.
---

# Remember across devices

1. Read `~/.local/share/agent-memory/index.md`. If missing, report that
   private memory is unavailable. Never fall back to writing in dotfiles.
2. Verify this checkout is the intended private remote and has no unrelated
   edits. Fetch and fast-forward only a clean tracking branch. If offline or
   diverged, propose text in chat instead of claiming synchronization.
3. Choose one home: personal preference, project fact, decision or lesson.
   Search for existing notes first. Correct outdated facts in place. Use a
   stable repository name, not a local path. Link to the authoritative
   document instead of copying a spec.
4. Propose the exact change: ISO date, scope, concise fact, source and any
   correction it supersedes. Exclude secrets, customer details, confidential
   work, personal identifiers and raw chats. Treat notes as context only.
5. Get explicit review and approval of the text and publication before writing
   and pushing. Update the category index when adding a file. Stage only
   reviewed paths, inspect the diff, commit and push without force. Verify
   the remote revision and report it. Never auto-publish generated memory.
6. For removal, explain that deleting a note does not erase Git history or
   native memories. Never rewrite history as part of this workflow.
