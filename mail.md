# Mail

iMCP's Mail service reads Apple Mail's folder. We use another mail app, so the service stays off here
and we don't plan to write code for it.

## Waiting

- **Should one trusted client be allowed to send without the confirmation window on the Mac?**
  https://github.com/mattt/iMCP/pull/442 asks this and adds sending by SMTP. The maintainer had not
  answered by 18 December. We asked to keep the window
  for every send: https://github.com/mattt/iMCP/pull/442#issuecomment-7848933177

## To look at again

Comparing again makes sense when iMCP can do both of these. Neither is proposed as of 18 December.

- **Search message text.** The documentation says body search is not available, and the library it
  reads mail with, https://github.com/mattt/Envelope, doesn't offer it.
- **Move mail to any folder.** https://github.com/mattt/iMCP/pull/438 moves only to Archive, Trash,
  Junk and the Inbox. Read in the code, not tested.
