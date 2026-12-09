## What and why

<!-- What changes, and why. Link the issue or the reference page in `docs/`. -->

## Checks

- [ ] `make lint typecheck test` passes locally
- [ ] Change to `web/` or to the API contract: `make web-check web-build` passes and the rebuilt app is committed
- [ ] Behaviour change: the part's reference page updated ([`docs/index.md`](../docs/index.md) says which), [`docs/decisions.md`](../docs/decisions.md) for a new lasting choice, [`docs/status.md`](../docs/status.md) if a version, default or reference changes
- [ ] API contract change: OpenAPI snapshot updated on purpose
- [ ] New dependency: permissive licence, reason given above
- [ ] No secret, no personal document, no paid call in tests
- [ ] Measurement (paid): cost stated, report committed under `evals/results/`
