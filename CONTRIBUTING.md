# Contributing

Issues and pull requests are welcome.

## Add a system

1. Find its name in the URL on [endoflife.date](https://endoflife.date), for example `alpine-linux`.
2. Add a line to `RULES` in `netbox_eol/matching.py`. The release must be the `cycle` from `https://endoflife.date/api/<name>.json`.
3. Add a real platform name to `netbox_eol/tests/test_matching.py`.

Names that cover more than one release must stay unmatched. **Unknown** is better than a wrong date.

## Rules

- No models and no migrations. What has to be stored goes to custom fields.
- Nothing from NetBox may be sent out, except by webhooks the user set up.
- A date entered by hand is never overwritten.

## Tests

The tests need a NetBox checkout with PostgreSQL and Redis. `.github/workflows/ci.yml` has the whole setup.

```bash
ruff check .
python manage.py test netbox_eol   # in the NetBox directory
```

## Style

- Code, comments and commit messages in English.
- Conventional commits: `feat:`, `fix:`, `docs:`, `refactor:`, `chore:`, `test:`.
- Add a line to `CHANGELOG.md` when users will notice the change.
- Screenshots and examples only with invented names and addresses.

Say in the pull request which NetBox version you tested with.
