#!/bin/bash
#
# Build every image and check that the parts work together, with a temporary
# database. It has its own compose project and ports, so it does not touch the
# app or the data of docker compose up. To run two at the same time, set
# TEST_PROJECT and the three ports in one of them.
#   bash scripts/test_app.sh

set -euo pipefail

export APP_PORT="${TEST_APP_PORT:-8190}"
export BACKEND_PORT="${TEST_BACKEND_PORT:-8191}"
export ADMINER_PORT="${TEST_ADMINER_PORT:-8192}"
# Never spend the real key in a test.
export LLM_API_KEY="replace-me"
readonly SITE="http://127.0.0.1:${APP_PORT}"
readonly COMPOSE=(docker compose
  --project-name "${TEST_PROJECT:-doubled-app-test}")

#######################################
# Delete the containers and the temporary database.
# Globals:
#   COMPOSE
# Outputs:
#   Writes the messages of the app to stderr when a check failed.
# Returns:
#   The status that the script had.
#######################################
clean_up() {
  local status="$?"
  if ((status)); then
    "${COMPOSE[@]}" logs >&2
  fi
  "${COMPOSE[@]}" down --volumes
  return "${status}"
}

#######################################
# Request an address and print its body.
# Arguments:
#   Address, and more options of curl.
# Outputs:
#   Writes the body to stdout.
# Returns:
#   0 when the answer is right, non-zero otherwise.
#######################################
fetch() {
  curl --fail --silent --show-error --retry 10 --retry-delay 1 \
    --retry-all-errors "$@"
}

#######################################
# Build, migrate, test and open the app.
# Globals:
#   ADMINER_PORT, BACKEND_PORT, COMPOSE, SITE
# Outputs:
#   Writes the progress to stdout.
# Returns:
#   0 when everything works, non-zero otherwise.
#######################################
main() {
  trap clean_up EXIT
  "${COMPOSE[@]}" build migrations backend frontend
  "${COMPOSE[@]}" up --detach --wait postgres

  echo "Migrations"
  "${COMPOSE[@]}" run --rm --no-deps migrations
  "${COMPOSE[@]}" run --rm --no-deps migrations pytest -q tests

  echo "Tests of the backend, with the database"
  "${COMPOSE[@]}" run --rm --no-deps backend pytest -q tests

  echo "The whole app"
  "${COMPOSE[@]}" up --detach --wait --no-deps backend
  "${COMPOSE[@]}" up --detach --wait --no-deps frontend adminer
  local body
  body="$(fetch "${SITE}/")"
  [[ "${body}" == *"<title"* ]]
  body="$(fetch "${SITE}/api/v1/station")"
  [[ "${body}" == *laboratory* ]]
  fetch --output /dev/null "http://127.0.0.1:${BACKEND_PORT}/api/v1/health"
  fetch --output /dev/null "http://127.0.0.1:${ADMINER_PORT}/"

  # Give the backend another address, as a deployment does: the page must find
  # it.
  "${COMPOSE[@]}" up --detach --wait --no-deps --force-recreate backend
  fetch --output /dev/null "${SITE}/api/v1/health"
  echo "The app works"
}

main "$@"
