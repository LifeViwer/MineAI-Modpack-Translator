# Release notes template

Use the following structure for the public GitHub Release body and maintained changelog. Replace placeholders, verify all links and remove empty sections before publication. Keep the same facts in Russian and English. The current [English changelog](../CHANGELOG.md) and [Russian changelog](../CHANGELOG_RU.md) show real examples.

```markdown
## <approved version> · <YYYY-MM-DD>

### Highlights

- <User benefit and important opt-in or compatibility condition>. ([PR #NN](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/NN) · [commit SHA](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/FULL_SHA) · [implementation](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/FULL_SHA/PATH))

### Changes

- <Behavior change>. (PR · commit · implementation)

### Fixes

- <Previously broken behavior and what now works>. (PR · commit · implementation)

### Validation and limitations

- <Exact candidate/test evidence with Actions link or PR evidence>.
- <Known limitations, unsupported formats, or not-run checks>.

**Full changelog:** <previous published tag>…<approved tag> (link the exact GitHub compare range).

**Contributors:** <verified names/links, if applicable>.
```

Record facts before publication, preserving any existing project release gates. If no version/tag has been approved, use **Unreleased** and an exact candidate comparison. Do not create a tag or Release from a template alone.
