<!--
Write everything in English. The title is a short imperative subject, such as
"Add the rooms". Keep one goal per pull request, in small commits. Delete the
sections marked "only if" that do not apply. The rules are in CLAUDE.md.
-->

## What changes and why

<!-- The problem, the solution and anything the reviewer should look at. -->

## How it was checked

<!-- The commands you ran and their results. Name what you did not check. -->

## Every pull request

- [ ] `docker compose run --rm checks` ends with "Everything is right".
- [ ] `bash scripts/test_app.sh` ends with "The app works".
- [ ] No check was disabled, or a comment next to it says why.
- [ ] Each layer keeps its one job, and imports only go down the layers.
- [ ] New behavior has tests that would fail if the code were wrong.
- [ ] The documents that the change affects are up to date.
- [ ] No secrets, and no names or texts of players in the logs.

## Only if a shared contract changes

- [ ] Nothing else is in this pull request.
- [ ] `docs/PLAN.md` says which open pieces it affects.

## Only if the database changes

- [ ] Tables change only through a new migration, with its `downgrade`.
- [ ] The schema `game` holds no names, texts or identifiers of `live`.

## Only if the page changes

- [ ] It follows the wireframes, and works at 390 px and with the keyboard.
- [ ] Every text is in Spanish and in English, and changing the language in the
      middle of a match keeps everything else as it was.

<!-- Add screenshots of the change, in both languages. -->
