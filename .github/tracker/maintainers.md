# Tracker notes for maintainers

Contributors never need this. The working model is `~/repos/agent-docs/docs/github-tracker.md`.

- `just tracker <command>` is the only way a root writes issues and the Project. It needs the tracker
  tools and credentials on the maintainer's machine; CI never uses it.
- `just tracker queue` lists open issues at Status `Ready` on the m7kni Project (number 2).
- `just tracker close <n> --pr <pr>` closes an issue after its pull request merged. It refuses a pull
  request that touches `.github/workflows/`: close those issues by hand with a reason.
- `just issue <ID>` prints the issue a legacy board id (`BMW-0004`) became. The map is
  `.github/tracker/id-map.json`; the frozen board documents are in git history before the Phase 1 scrub commit.
- Never delete an issue. The Renovate Dependency Dashboard (#5) is never queued or ticked.
