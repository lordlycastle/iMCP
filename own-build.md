# Our own build

## To decide on 31 December

- **Whether to build and install our own copy.** Only worth it if
  https://github.com/mattt/iMCP/pull/454 still has no answer by then. It would be the latest release
  plus our open pull requests.

## What is known

Read in the code, not tried.

- **Updates.** The app updates itself from the original project, so our copy needs that turned off, and
  its own name and bundle identifier. Otherwise the next release could replace it.
- **Signing.** A self-made certificate should do for most services. Weather needs a paid Apple
  developer account.
- **Upkeep.** Each new release means putting our changes on top, running the tests and building again.
  Security fixes reach us only then.
