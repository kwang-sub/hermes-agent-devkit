#!/usr/bin/env bash
# Isolated Linux CI smoke test. Exercise real Compose, never the user's DevKit.
set -euo pipefail
[[ ${GITHUB_ACTIONS:-} == true ]] || { echo "GitHub Actions only"; exit 1; }
unset COMPOSE_PROJECT_NAME COMPOSE_FILE MODE
root=$(mktemp -d)
export LOCALAPPDATA='C:\Users\fixture\AppData\Local'
export HERMES_DEVKIT_UPDATE_HISTORY_ROOT="$root/history"
mkdir -p "$root/repo/scripts" "$root/repo/custom-skills"
cp update-devkit.ps1 "$root/repo/"
cp scripts/devkit-mounts.ps1 "$root/repo/scripts/"
cd "$root/repo"
name="devkit-reuse-${RANDOM}-$$"
trap 'docker compose down -v --rmi local || true; rm -rf "$root"' EXIT
# The Windows suite covers the profile preflight. This image only tests lifecycle.
echo '$global:LASTEXITCODE=0' > scripts/init-devkit.ps1
# The Alpine fixture has no Hermes, Windows docker endpoint or s6 tree.
echo 'param($Mode,$Container); if ($Mode -ne "ensure" -or !$Container) { throw "Missing design setup" }; $global:LASTEXITCODE=0' > scripts/design-plugins.ps1
echo 'FROM alpine:3.22' > Dockerfile
echo 'first' > custom-skills/SKILL.md
cat > compose.yml <<YAML
name: $name
services:
  hermes:
    build: .
    image: $name:local
    container_name: $name
    command: ["sleep", "600"]
    working_dir: /workspace
    environment:
      HERMES_CONTAINER_CUSTOM_SKILLS_PATH: /workspace/custom-skills
      MODE: \${MODE:-initial}
    volumes:
      - .:/workspace
      - data:/opt/data
volumes:
  data: {}
YAML
git init -q -b dev
git add .
commit() { git -c user.name=CI -c user.email=ci@example.invalid commit -qm "$1"; }
commit initial
update() { pwsh -NoProfile -File ./update-devkit.ps1 -NoPull -Container "$name" "$@"; }
identity() { docker inspect --format '{{.Id}} {{.State.StartedAt}}' "$name"; }
docker compose up -d --build
update
before=$(identity)
docker exec "$name" touch /opt/data/keep
echo second > custom-skills/SKILL.md
git add custom-skills
commit skills
update | tee "$root/log"
grep -F '[SKIP] Image inputs' "$root/log"
grep -F '[REUSE]' "$root/log"
test "$before" = "$(identity)"
test "$(docker exec "$name" cat /workspace/custom-skills/SKILL.md)" = second
export MODE=changed
update -CheckOnly
test "$before" = "$(identity)"
update | tee "$root/log"
grep -F '[SKIP] Image inputs' "$root/log"
test "$before" != "$(identity)"
test "$(docker exec "$name" printenv MODE)" = changed
docker exec "$name" test -f /opt/data/keep
echo '[PASS] Live container identity and start time preserved; configuration applied with data intact'
