# p00-device-registry

## CI

Every push to `dev` runs `.github/workflows/runner-check.yml` on the self-hosted runner `VM01`
(labels `self-hosted`, `docker`) on the EC2 host.

## Deploy

A push to `dev` whose commit message contains "deploy" runs `.github/workflows/deploy.yaml` on `VM01`:
build, push `<hub-user>/device-registry:v2` to Docker Hub, `docker compose up -d`, check `/health` on port 8000.

## Rollback

Every deploy pushes `<hub-user>/device-registry:<commit-sha>`. To go back, run the deploy workflow by hand (Actions > deploy > Run workflow) with the SHA of a release that worked.
