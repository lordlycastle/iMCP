# The floor

This branch is not part of iMCP, and nothing on it is meant for the
[original project](https://github.com/mattt/iMCP). It holds the path that our own changes take
before we offer them there, and the checks on that path.

- [`lines/change.md`](lines/change.md): the steps, from the goal to the change working in an
  installed iMCP.
- [`jigs/`](jigs/): the checks. Each answers one question with yes, no or cannot tell, and says
  beside its program what it does not notice.

[`jigs/station`](jigs/station) is not a check. It keeps the private record of which steps a change
has been through, and says which one is next.

| Check | Question |
|---|---|
| [fit-to-send](jigs/fit-to-send.md) | Is there nothing in the change that should not leave? |
| green-on-current-main | Did iMCP's own build and tests pass on the change together with this branch as it is now? |
| [proven-in-the-real-app](jigs/proven-in-the-real-app.md) | Was everything promised as proof seen in the running app, at this version? |
| [as-fast-as-before](jigs/as-fast-as-before.md) | Is every timed call at most 10% slower than before the change? |

All four only report. Nothing stops a pull request, here or in the original project.
green-on-current-main needs GitHub Actions to be switched on in this fork.

A change goes into a practice pull request from its own branch into this one. The checks leave
their answers there as one comment, and it is closed without merging. The program that runs
them, `green-on-current-main` and the line that `extends: change` refers to are not public.

This branch is the original `main` with three differences: this folder, `floor` in the list of
branches that `.github/workflows/ci.yml` tests pull requests for, and no macOS 27 build there,
because GitHub gives this fork no machine for it. The original project still builds on macOS 27
when it gets the real pull request. `main` in this fork stays the same as the original.

Test the checks with `python3 -m unittest discover -s .floor/tests`.
