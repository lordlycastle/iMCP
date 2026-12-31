# Our own build

## Not needed for now

- **Decided on 31 December: no own copy yet.** The maintainer reviewed
  https://github.com/mattt/iMCP/pull/454 three times in two weeks and released the logging change in
  1.10.0, so waiting for the original is enough. Look again if a review stalls for weeks.

## What is known

Read in the code, not tried.

- **Updates.** The app updates itself from the original project, so our copy needs that turned off, and
  its own name and bundle identifier. Otherwise the next release could replace it.
- **Signing.** A self-made certificate should do for most services. Weather needs a paid Apple
  developer account.
- **Upkeep.** Each new release means putting our changes on top, running the tests and building again.
  Security fixes reach us only then.
