# Logging

## Waiting

- **Tool and client names in the log are in review.** https://github.com/mattt/iMCP/pull/455 makes the
  tool-call lines say which tool was called and by which client. The maintainer's four changes from 17
  December are pushed. Last checked on 17 December, at commit e3ac869.

## To offer

- **A very long client name can hold up the approval dialog.** iMCP cleans up the whole name on the
  main thread before it shows the dialog. This is also so on `main`. We told the maintainer and left it
  alone: https://github.com/mattt/iMCP/pull/455#issuecomment-7822064238

## To check in #455

- **A signed Release build.** Only Debug builds were tested.
- **The commit after the rebase.** The run in the real app used the commit before it. The log lines
  have the same text, but two of them moved to another file.
- **Tools added while iMCP runs.** A new tool would show as "unknown tool" until the client reconnects.
  iMCP doesn't add tools that way today. Read in the code.

## Done

Nothing yet.
