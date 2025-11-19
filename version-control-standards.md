# Version Control Standards for Quant Teams

1. Repository Structure
- Standardized folder organization (e.g., `/strategies`, `/backtest`, `/data`, `/utils`)
- Consistent naming conventions for files and directories
- Clear separation between research code and production code

2. Branching Strategy
- **Main/Master branch:** Production-ready code only
- **Development branch:** Integration testing
- **Feature branches:** Individual strategy development (e.g., `feature/momentum-strategy-v2`)
- **Hotfix branches:** Emergency fixes to live trading systems

3. Commit Standards
- Meaningful commit messages (e.g., "Add RSI filter to momentum strategy" not "update code")
- Atomic commits (one logical change per commit)
- Include ticket/issue numbers if using project management tools

4. Code Review Process

- Pull requests required before merging to protected branches (e.g., `main`, `production`). Direct pushes to these branches are prohibited.
- Branch protection rules must enforce required status checks and review approvals.

- Reviewers & approvals:
	- Minimum 1 reviewer required for non-production changes; 2 reviewers recommended for strategy logic or risk-sensitive changes.
	- The PR author cannot be the sole approver.
	- At least one reviewer should be outside the strategy owner team for cross-checks on risk and operational impact.

- CI & gating:
	- All automated checks (unit tests, linters, type checks, security/static-analysis, and any performance/regression checks) must pass before a merge is allowed.
	- Strategy changes that affect execution or risk must include a summary of backtest/paper results and any regression comparisons.

- PR scope & size:
	- Keep PRs small and focused. Large refactors should be split into multiple PRs where possible.
	- As a guideline, PRs changing >500 lines of code should include an explicit justification and may require extra reviewers.

- Review checklist (items that should be completed before merge):
	- [ ] Tests added/updated for the change (unit + integration where applicable)
	- [ ] Linting and type checks pass
	- [ ] Backtest or benchmark results attached when strategy logic is modified
	- [ ] README or strategy documentation updated if behavior changes
	- [ ] No secrets or credentials present in diffs
	- [ ] Configuration or environment changes documented (including required secrets or external resources)
	- [ ] Risk assessment included for live-deployment-impacting changes (drawdown, capital, limits)

- Labels & metadata:
	- Use labels to classify PRs: `strategy`, `bug`, `hotfix`, `docs`, `performance`, `ops`.
	- Reference related issue/ticket numbers in the PR description.

- SLAs & turnaround:
	- Aim to respond to review requests within 48 business hours. For hotfixes, use an expedited review path and include the `hotfix` label.

- Merge policy:
	- Use "Squash and merge" to keep the main history concise, or follow your team's chosen merge style consistently.
	- Ensure the merge commit or squash message includes a short changelog and the version tag when preparing a release.

- Backporting & hotfixes:
	- Document backport procedures for production fixes and use hotfix branches with expedited reviews.

PR template (example to add to `.github/PULL_REQUEST_TEMPLATE.md`):

```
Title: [brief descriptive title]

Description:
- What changed and why
- Related issue/ticket: #

Checklist:
- [ ] Tests added/updated
- [ ] Backtest/regression results attached (if strategy change)
- [ ] Docs/README updated
- [ ] No secrets in diff

Risk assessment (for live-impacting changes):
- Expected drawdown change, expected slippage, other operational notes

Reviewer suggestions:
- @name1 @name2
```

5. Security & Sensitive Data
- Never commit API keys, passwords, or credentials
- Use `.gitignore` for data files, model weights, and logs
- Separate config files for different environments

6. Documentation Requirements
- README files for each strategy
- Docstrings for all functions
- Change logs for strategy modifications
- Performance metrics documentation

7. Tagging & Releases
- Version tags for production deployments (e.g., `v1.2.0`)
- Release notes documenting changes
- Rollback procedures documented
