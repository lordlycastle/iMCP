# Logging

## To offer

- **A very long client name can hold up the approval dialog.** iMCP cleans up the whole name on the
  main thread before it shows the dialog. This is also so on `main`. We told the maintainer and left it
  alone: https://github.com/mattt/iMCP/pull/455#issuecomment-7822064238

## To check after a release

- **A signed Release build.** Only Debug builds were tested.
- **The merged version in the app.** The run in the real app used the commit before the last rebase.
  The log lines have the same text, but two of them moved to another file.
- **Tools added while iMCP runs.** A new tool would show as "unknown tool" until the client reconnects.
  iMCP doesn't add tools that way today. Read in the code.

## Done

- **Tool and client names in the log** merged on 18 December:
  https://github.com/mattt/iMCP/pull/455
