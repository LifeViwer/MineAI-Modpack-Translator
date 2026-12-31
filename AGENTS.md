# Repository instructions

## Release notes and changelog

Every material user-facing feature, behavior change, compatibility change, or fix must have a concise entry in `CHANGELOG.md` before the associated work is considered complete. Keep the English and Russian entries synchronized. Use the existing **Unreleased** section, not a fictional release number. Documentation-only housekeeping need not get its own release bullet unless useful to users.

Use this release-note structure in both the changelog and the GitHub Release body:

- **Highlights** — the most useful new capabilities (typically 2–5 bullets).
- **Changes** — other improvements, compatibility or behavior changes.
- **Fixes** — concrete problems corrected.
- **Validation and limitations** — verified scope and evidence; distinguish local/mock tests from real provider or in-game tests.
- **Full changelog** — link the previous released tag to the exact candidate/release tag. Before approval, label any commit comparison as a candidate, not a release.

Write for players and operators first: what now works, what needs to be enabled, and what remains unsupported. Group duplicate commits into a single feature; avoid raw commit-log dumps. Preserve technical constraints and credit contributors only where verified. For each material bullet, link its actual PR(s), the full-SHA implementation or integration commit, and one or more immutable source paths (use `blob/<full-sha>/<path>`). Source links in every language must point to the same evidence. Use the correct repository for each PR (fork vs upstream) and do not invent entries, IDs, authors, versions or successful checks. For direct commits with no PR, link the commit and source and state that no PR exists.

Before a release, review the candidate tree and exact merged range, verify links and ancestry, split items into sections, and copy the reviewed version section (including language links and validation limitations) into the GitHub Release body. A GitHub Actions artifact is a test build, not a signed release. A tag, release, upload, publish or merge requires the project's normal explicit owner approval; this guide does not change those gates. Use `CHANGELOG.md` and `CHANGELOG_RU.md` as the maintained notes, and `docs/release-notes-template.md` as the reusable release-body template. Never rewrite historical notes to imply changes shipped earlier.

If a PR has not yet merged, draft its changelog entry with the verified PR branch commit and source links; replace those links with the merge/integration SHA when finalizing notes. Do not list unmerged work as shipped.
