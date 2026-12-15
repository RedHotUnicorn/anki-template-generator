# Contributing and PR workflow

The integration branch for active development is `dev`. Pull requests for new work should target `dev`, not `main`.

## Start each task from the latest dev

Before creating a task branch:

```bash
git switch dev
git pull --ff-only origin dev
git switch -c feature/short-task-name
```

Keep each pull request focused on one feature or one maintenance task. Avoid starting multiple long-lived branches from an old `dev` snapshot when the changes touch shared runtime, tests, generated examples, or documentation.

## Before opening or merging a PR

Run the same checks as CI:

```bash
python3 scripts/update_baseline.py --check
python3 -m unittest -v
git diff --check
```

When a behavior change intentionally changes generated output:

1. Generate the example bundle and inspect the actual HTML/CSS/JavaScript diff.
2. Run `python3 scripts/update_baseline.py --write`. This generates every baseline scenario twice and refuses to write if the two runs differ.
3. Review the manifest diff. Do not edit SHA-256 values by hand.
4. Regenerate any checked-in example bundle affected by the change.

## Keep a task branch current

When another PR is merged into `dev` before yours, update your branch before merging:

```bash
git fetch origin
git switch feature/short-task-name
git merge origin/dev
```

Resolve conflicts by keeping both independent changes where appropriate. Regenerate output baselines only after the combined implementation is in place, then run all checks again and push the updated branch.

Do not force-push or recreate the branch just to resolve ordinary conflicts. Do not merge a PR until its checks pass and GitHub reports no merge conflicts.

## After a PR is merged

Start the next task from a refreshed `dev`:

```bash
git switch dev
git pull --ff-only origin dev
```

This keeps the history linear enough to review, avoids accidentally building on stale code, and makes each PR easier to validate independently.

## Protect the integration branch

After the first successful run on `dev`, add a branch protection rule for the exact branch name `dev` in GitHub Settings → Branches. Require pull requests before merging and require these status checks:

- `Python 3.11`
- `Python 3.12`

Also block force pushes and branch deletion. Review approval is optional for this single-maintainer project; the important safeguards are the PR path and both CI jobs. The workflow runs on pushes to `dev` as well as on pull requests, so the merged integration commit is checked too.
