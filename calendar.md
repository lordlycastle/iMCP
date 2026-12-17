# Calendar

## Waiting

- **Asking before a change reaches other people is in review.** https://github.com/mattt/iMCP/pull/454
  shows a window before a client changes an event with guests. On 17 December the maintainer asked for
  five changes. They are built and pass the tests, and still need a run in the real app before a push.
- **The issue closes when that merges:** https://github.com/mattt/iMCP/issues/452

## After a release has it

- **Check that the released app asks.** Until then, a client can change or delete an event with guests
  and iMCP doesn't ask. Tested on `main` with an iCloud calendar: the guest got a cancellation email.

## To check in #454

- **Accounts other than iCloud.** Google and Exchange were not tested.
- **A large calendar.** For "this and all future events", iMCP searches four years for guests, twice
  if the change is approved. The time that takes was not measured.
- **Calendars shared with other people.** Some providers may tell the members about a change. EventKit
  doesn't say who shares a calendar, so iMCP can't ask. Read in the code, not tested.
- **Turning off a tool or all of Calendar while the window is open.** Approving still makes the change,
  because only the calendar and "Allow tools that make changes" are checked again. Read in the code.

## Small gaps in the window

Read in the code, not raised with the maintainer.

- An event that repeats every two weeks is shown as "Weekly".
- The time of an alarm that sends email isn't shown.
- A new event that ends before it starts can still ask, and then fails to save.

## Done

Nothing yet.
