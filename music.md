# Music

## Waiting

- **The playlist tools are in review.** https://github.com/mattt/iMCP/pull/440 adds creating, editing
  and reordering playlists. All four changes the maintainer asked for on 14 December are in the code.
  Last checked on 17 December, at commit c20a91c.
- **No answer yet on our comment there.** It says that playlist covers can be set by script, that
  descriptions are cut at 255 characters, and that a delete handler is unused:
  https://github.com/mattt/iMCP/pull/440#issuecomment-7822327128
- **Two open pull requests each add a `music_library_add` tool.** The maintainer's own,
  https://github.com/mattt/iMCP/pull/457, also takes albums, playlists and music videos, and leaves
  changes to Music on by default. #440 takes songs only and turns them off for new installs.

## To offer once #440 merges

One small pull request each.

- **Setting a playlist's cover.** It works through `osascript` on macOS 26.2 with Music 1.6.2, and the
  covers sync to an iPhone. Not tried: macOS 27.3, or an app in App Sandbox such as iMCP.
- **Limiting changes to playlists that iMCP made.** With changes on, a client can edit any playlist
  the person filled. Calendar already has such a limit: https://github.com/mattt/iMCP/pull/437
- **Play counts, skip counts and last-played dates in library search.** Apple's iTunesLibrary
  framework has all of them, and #440 already reads the library through it.

## To try once a release has the playlist tools

On one scratch playlist, comparing it right after and again the next day:

- Create it, add catalog songs, reorder, and replace one song.
- Reorder with a song in it that isn't in the library.
- Set a description longer than 255 characters, both at creation and by update.
- Connect a script as a client with an iMCP credential.

## To check in #440

Read in the code, not tested, and not raised there yet.

- **A reorder checks the playlist's order once, then copies songs, then deletes by position.** Between
  the copying and the deleting it checks only the number of songs, and the script may run for up to
  15 minutes. A change from another device in between might remove the wrong song.
- **Waking iCloud rewrites the description.** Before an edit that follows a pause, the script sets the
  playlist's description to itself plus a space, then back. If the description is longer than 255
  characters, that might shorten it.

## Done

- The covers, descriptions and unused handler were raised on 17 December:
  https://github.com/mattt/iMCP/pull/440#issuecomment-7822327128
