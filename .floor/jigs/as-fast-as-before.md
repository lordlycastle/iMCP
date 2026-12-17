---
jig: as-fast-as-before
question: Is every timed call at most 10% slower than before the change?
run: as-fast-as-before
mode: reports
because: nothing yet; proof also means that a change does not slow the app down
approved: 2026-12-17
---

# As fast as before

It compares the medians under `calls` in the record that
[proven-in-the-real-app](proven-in-the-real-app.md) describes.

- **yes**: every timed call is at most 10% slower than before.
- **no**: one is slower than that, or nothing was timed at this commit or one that gives the same app.
- **cannot tell**: none is slower, but one was timed fewer than 30 times; a name is not that of a
  tool; or the app was not tied to its commit.

The comment on the pull request names the tools. The times are shown when it is run by hand.

The check cannot time anything itself: that needs the running app, which asks a person to let
each new client in.

Not noticed: a slow call that nobody timed, one that got fast because it fails, a few slow calls
among many fast ones, memory, battery, and many clients at once.
