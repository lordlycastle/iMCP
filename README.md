# Backlog

What we still mean to do, check or offer for [iMCP](https://github.com/mattt/iMCP). This branch holds
only notes. It shares no history with `main`, and nothing on it is meant for the original project.

One file per area:

- [`calendar.md`](calendar.md): asking before a change reaches other people
- [`logging.md`](logging.md): tool and client names in the log
- [`mail.md`](mail.md): sending, and when to compare Mail again
- [`music.md`](music.md): playlists, covers and the Music library
- [`own-build.md`](own-build.md): keeping our own copy of the app

## Adding to it

- **This fork is public.** Leave out private repos, real events, names, addresses and playlist titles.
- One short entry per item: the problem, what is known, and a full link. Leave the fix for later.
- Say whether something was tested or only read in the code.
- Before a push, run the fork's privacy check from the `floor` branch:
  `.floor/jigs/fit-to-send --before-push --dir <clone> --base origin/backlog --head backlog`
- Keep to your own area's file, and pull before you push, because several sessions write here.
- When an item is done, move it to the file's "Done" section with a link to what closed it.
