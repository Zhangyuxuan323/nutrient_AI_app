#!/usr/bin/env bash
# Redeploys the current working tree to the demo EC2 instance. Does not touch
# the server's .env (secrets stay server-side; edit them over SSH if needed).
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
host_file="$repo_root/infra/aws/host.txt"

if [[ ! -f "$host_file" ]]; then
    echo "Missing $host_file. Put the server as 'user@host' on one line (gitignored)." >&2
    exit 1
fi

target="$(cat "$host_file")"
key="$HOME/.ssh/foodtaste-deploy.pem"

echo "Syncing repo to $target ..."
rsync -az --delete -e "ssh -i $key" \
  --exclude='.git' --exclude='node_modules' --exclude='.expo' --exclude='__pycache__' \
  --exclude='*.egg-info' --exclude='.env' --exclude='dist' --exclude='coverage' \
  --exclude='.pytest_cache' --exclude='.mypy_cache' --exclude='.ruff_cache' --exclude='*.db' \
  "$repo_root"/ "$target:/home/ec2-user/app/"

echo "Rebuilding and restarting containers ..."
ssh -i "$key" "$target" \
  'cd ~/app && docker compose --project-directory . --env-file .env -f infra/docker/docker-compose.prod.yml up -d --build'

echo "Redeploy complete."
