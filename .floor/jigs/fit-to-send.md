---
jig: fit-to-send
question: Is there nothing in the change that should not leave?
run: fit-to-send
mode: reports
because: nothing here yet; what is pushed to a public fork cannot be taken back
approved: 2026-12-17
---

# Fit to send

It reads every commit that the original project does not have, not only the result.

- **yes**: none of what it looks for is there.
- **no**: a file of this floor, a match with the private lists, a possible secret, or an email
  address that is not a GitHub noreply address.
- **cannot tell**: there is a part that a person has to look at, such as a picture or text that is
  not UTF-8; there is a merge commit; or a list or `gitleaks` is missing.

The gate runs on a pull request, and by then the commits are public. So run it on the clone
before the push:

    .floor/jigs/fit-to-send --before-push --dir <clone> --base upstream/main --head <branch>

The comment on the pull request only gets the number of things found. A comment that said where
they are would lead people to them. Run by hand, the check lists the places too.

The private lists are `private-words.txt`, and `private-in-messages.txt` for what is only
private in a commit message or a pull request. They are in `~/.local/state/imcp-floor/`, with
one regular expression per line.

Not noticed: something private that is in no list, such as a real event or a person's name, a
match that is split over two lines, and the text of the pull request in the original project.
