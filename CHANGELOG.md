# Changelog

[Русский](CHANGELOG_RU.md) · [Release note template](docs/release-notes-template.md)

## Unreleased — 10.0.0 - BETAv18.3

### Highlights

- Russian glossary checks accept supported inflections and flag mismatched adjective endings. [PR #36](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/36). [f57a216dbfad386ac32dc0a018447f047b30fa38](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/f57a216dbfad386ac32dc0a018447f047b30fa38) · [mineai/translation_quality.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/f57a216dbfad386ac32dc0a018447f047b30fa38/mineai/translation_quality.py)

### Changes

- Qt keeps model, task and build details visible. App and test build versions now match. [PR #36](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/36). [bec305af8b10870c799ded8f56d8ac3606e776f9](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/bec305af8b10870c799ded8f56d8ac3606e776f9) · [mineai/gui_qt/main_window.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/bec305af8b10870c799ded8f56d8ac3606e776f9/mineai/gui_qt/main_window.py) · [mineai/gui_qt/widgets.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/bec305af8b10870c799ded8f56d8ac3606e776f9/mineai/gui_qt/widgets.py) · [mineai/__init__.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/bec305af8b10870c799ded8f56d8ac3606e776f9/mineai/__init__.py) · [.github/workflows/tests.yml](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/bec305af8b10870c799ded8f56d8ac3606e776f9/.github/workflows/tests.yml)

- Mod labels and quantities are recognized in context. [PR #36](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/36). [fcac495ab859e21fb6c713f56043b43148d58ad4](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/fcac495ab859e21fb6c713f56043b43148d58ad4) · [mineai/mod_labels.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/fcac495ab859e21fb6c713f56043b43148d58ad4/mineai/mod_labels.py) · [mineai/text_processing.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/fcac495ab859e21fb6c713f56043b43148d58ad4/mineai/text_processing.py)

### Fixes

- Cache validation and JSON output reject extra arguments even after quote removal and preserve `/team join in` and `/execute if entity Steve run say hello`. Direct commit, no PR. [9119c6097c8da32f7aa76acb2a4dbdc6f992e7d5](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/9119c6097c8da32f7aa76acb2a4dbdc6f992e7d5) · [mineai/formatkit_bridge.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/9119c6097c8da32f7aa76acb2a4dbdc6f992e7d5/mineai/formatkit_bridge.py)
- Agreement checks accept the Russian instrumental variants “кирпичною оградою” and “лошадями-скелетами”. Direct commit, no PR. [9119c6097c8da32f7aa76acb2a4dbdc6f992e7d5](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/9119c6097c8da32f7aa76acb2a4dbdc6f992e7d5) · [mineai/translation_quality.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/9119c6097c8da32f7aa76acb2a4dbdc6f992e7d5/mineai/translation_quality.py)

- Russian glossary checks flag inconsistent case or number in supported compound creature names. [PR #36](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/36). [d9fad15351110e48942627650c98c1468b85404f](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/d9fad15351110e48942627650c98c1468b85404f) · [mineai/translation_quality.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/d9fad15351110e48942627650c98c1468b85404f/mineai/translation_quality.py)
- Locale validation and output preserve `/omegamute listen all` with or without quotation marks. [PR #36](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/36). [03f3254938bfdcfed0209ec125290f173785a57d](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/03f3254938bfdcfed0209ec125290f173785a57d) · [mineai/formatkit_bridge.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/03f3254938bfdcfed0209ec125290f173785a57d/mineai/formatkit_bridge.py)
- Sidebar cache paths and model IDs wrap without adding invisible characters to the value returned by the widget. [PR #36](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/36). [a9322ad7a5a4c50a01c8e39de9b687f028744960](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/a9322ad7a5a4c50a01c8e39de9b687f028744960) · [widgets.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/a9322ad7a5a4c50a01c8e39de9b687f028744960/mineai/gui_qt/widgets.py)

- Protect punctuation and command arguments during translation and recheck markers in cached results. [PR #36](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/36). [fcac495ab859e21fb6c713f56043b43148d58ad4](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/fcac495ab859e21fb6c713f56043b43148d58ad4) · [mineai/formatkit_bridge.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/fcac495ab859e21fb6c713f56043b43148d58ad4/mineai/formatkit_bridge.py) · [mineai/engines/service.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/fcac495ab859e21fb6c713f56043b43148d58ad4/mineai/engines/service.py) · [mineai/text_processing.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/fcac495ab859e21fb6c713f56043b43148d58ad4/mineai/text_processing.py)

- In-place book translation no longer reports a bad ZIP when earlier entries shift during rewriting. [PR #36](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/36). [27fbb7786514880a3010dc643346b7db710af64d](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/27fbb7786514880a3010dc643346b7db710af64d) · [mineai/processors/jar.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/27fbb7786514880a3010dc643346b7db710af64d/mineai/processors/jar.py)

### Validation and limitations

- Offscreen Qt tests checked log autoscroll after redraws, not native Windows behavior. [PR #36](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/36). [e1b522c2669b11290e69e0bdeda67e7fff581aa4](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/e1b522c2669b11290e69e0bdeda67e7fff581aa4) · [tests/test_qt_windows_ux.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/e1b522c2669b11290e69e0bdeda67e7fff581aa4/tests/test_qt_windows_ux.py)
- Synthetic glossary tests checked that Brick Wall retains its material and known modifiers. Validation rules are unchanged. [PR #36](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/36). [9dfa0b5d720d386ecccd44baf4b5acf27c0314c6](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/9dfa0b5d720d386ecccd44baf4b5acf27c0314c6) · [tests/test_term_inflections.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/9dfa0b5d720d386ecccd44baf4b5acf27c0314c6/tests/test_term_inflections.py)
- Offline archive checks used a mock translator, not live generation or in-game testing. [PR #36](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/36). [27fbb7786514880a3010dc643346b7db710af64d](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/27fbb7786514880a3010dc643346b7db710af64d) · [tests/test_jar_inplace_safety.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/27fbb7786514880a3010dc643346b7db710af64d/tests/test_jar_inplace_safety.py)

### Full changelog

[PR #36: BETAv18.2 → BETAv18.3 (build 89)](https://github.com/LifeViwer/MineAI-Modpack-Translator/compare/f0cad01d35b5988d477a3c8464eb324b70403db3...81447f2785d88edee2fbd7da9260946634fa5b60)

## Unreleased — 10.0.0 - BETAv18.2

### Highlights

- Download verified Mojang language files without installing Minecraft. Select Auto, download once, then reuse offline. [#35](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/35) · [d8f95c1](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/d8f95c110c588cdd202511ea99cd215b0ddf073e) · [mineai/minecraft_resources.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/d8f95c110c588cdd202511ea99cd215b0ddf073e/mineai/minecraft_resources.py)

### Changes

- Updated default prompts for mods, books, quests and technical text. Custom prompts remain editable. [#35](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/35) · [d8f95c1](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/d8f95c110c588cdd202511ea99cd215b0ddf073e) · [mineai/engines/llm_common.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/d8f95c110c588cdd202511ea99cd215b0ddf073e/mineai/engines/llm_common.py)

- Connection labels and dictionary counts distinguish terms from post-processing. Job starts wait for terminology downloads. [#35](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/35) · [d8f95c1](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/d8f95c110c588cdd202511ea99cd215b0ddf073e) · [mineai/gui_qt/main_window.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/d8f95c110c588cdd202511ea99cd215b0ddf073e/mineai/gui_qt/main_window.py)

### Fixes

- Protect mod names in compatibility settings and recognize loader-qualified contexts. [#35](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/35) · [d8f95c1](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/d8f95c110c588cdd202511ea99cd215b0ddf073e) · [mineai/mod_labels.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/d8f95c110c588cdd202511ea99cd215b0ddf073e/mineai/mod_labels.py)

- Recognize compound mob names, check egg drop probabilities and reject added glossary arrows, including on cache reads. [#35](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/35) · [d8f95c1](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/d8f95c110c588cdd202511ea99cd215b0ddf073e) · [mineai/translation_quality.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/d8f95c110c588cdd202511ea99cd215b0ddf073e/mineai/translation_quality.py)

### Validation and limitations

- 382 offline tests; live local generation and Mojang 1.21.1 checked separately. Review grammar and meaning manually. No in-game testing. Legacy .lang-only downloads are unsupported. [#35](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/35) · [d8f95c1](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/d8f95c110c588cdd202511ea99cd215b0ddf073e) · [docs/TERMS182.md](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/d8f95c110c588cdd202511ea99cd215b0ddf073e/docs/TERMS182.md)

### Full changelog

[Candidate: v9.3.1-beta → BETAv18.2](https://github.com/LifeViwer/MineAI-Modpack-Translator/compare/v9.3.1-beta...d8f95c110c588cdd202511ea99cd215b0ddf073e)

## Unreleased — 10.0.0 - BETAv18.1

### Highlights

- Discover local Minecraft language files or select a folder. User terms take priority. No bundled game assets. [#34](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/34) · [3e67363](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/3e67363f574517745c18eda37439a880dfc53800) · [mineai/local_terms.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/3e67363f574517745c18eda37439a880dfc53800/mineai/local_terms.py)

### Changes

- Bypass cache in the GUI. Unclassified rows are separate from skips. Found counts are estimates. [#34](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/34) · [3e67363](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/3e67363f574517745c18eda37439a880dfc53800) · [mineai/runtime/state.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/3e67363f574517745c18eda37439a880dfc53800/mineai/runtime/state.py)

### Fixes

- Recheck cached results and model identity. Retry rejected rows with context, including complex markers. [#34](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/34) · [3e67363](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/3e67363f574517745c18eda37439a880dfc53800) · [mineai/engines/service.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/3e67363f574517745c18eda37439a880dfc53800/mineai/engines/service.py)

### Validation and limitations

- 360 offline tests; 200 simulated controls. Names and meaning checks are heuristic. Do not switch models mid-job: transient changes can escape detection. Real generation and in-game results unverified. [#34](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/34) · [3e67363](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/3e67363f574517745c18eda37439a880dfc53800) · [docs/QA181_RU.md](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/3e67363f574517745c18eda37439a880dfc53800/docs/QA181_RU.md)

### Full changelog

[Candidate: BETAv18 → BETAv18.1](https://github.com/LifeViwer/MineAI-Modpack-Translator/compare/32916471338d43a95d72bd48c25246e155300451...3e67363f574517745c18eda37439a880dfc53800)

## Unreleased — 10.0.0 - BETAv18

### Highlights

- Choose Check to distinguish configured credentials from a connected API with the selected model listed. No translation is sent. No PR yet · [d921415](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/d921415d402449a5d6ddec3c0b27f572d12392b6) · [mineai/engines/model_check.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/d921415d402449a5d6ddec3c0b27f572d12392b6/mineai/engines/model_check.py)

- Use local Minecraft language pairs and mod context for terminology warnings. [#32](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/32) · [a362b26](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/a362b261dffff3a411e7cba69623405bc4c03590) · [mineai/local_terms.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/a362b261dffff3a411e7cba69623405bc4c03590/mineai/local_terms.py)

### Changes

- Identify the EXE by build number, UTC date and Git SHA in the header tooltip and startup log. No PR yet · [fc24694](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/fc2469435a220e9abb932ba6f6f562d8a2792414) · [mineai/gui_qt/main_window.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/fc2469435a220e9abb932ba6f6f562d8a2792414/mineai/gui_qt/main_window.py)

- Refresh stock Minecraft prompts on load without replacing custom rules. No PR yet · [5b7d9ea](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/5b7d9ead96ab949279aae0096513d1723910fd40) · [mineai/engines/llm_common.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/5b7d9ead96ab949279aae0096513d1723910fd40/mineai/engines/llm_common.py)

- Windows version and responsive window title checked in CI. [#32](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/32) · [39e5fda](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/39e5fda3375b1a89914637c29233691a4d702dfc) · [.github/workflows/tests.yml](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/39e5fda3375b1a89914637c29233691a4d702dfc/.github/workflows/tests.yml)

### Fixes

- Separate connection and read timeouts; limit retries. [#32](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/32) · [d6e269c](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/d6e269c236b0ba3f6a839f4daedcb7da33ab7a66) · [mineai/engines/openrouter.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/d6e269c236b0ba3f6a839f4daedcb7da33ab7a66/mineai/engines/openrouter.py)

- Preserve format diagnostics and reject damaged formatting. [#32](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/32) · [a362b26](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/a362b261dffff3a411e7cba69623405bc4c03590) · [mineai/engines/service.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/a362b261dffff3a411e7cba69623405bc4c03590/mineai/engines/service.py)

- Preserve implicit format argument order and display Windows paths correctly. [#32](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/32) · [89869ec](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/89869ecf9461119e341a4165ae6bc285a765f54d) · [validation](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/89869ecf9461119e341a4165ae6bc285a765f54d/mineai/translation_quality.py) · [29eef20](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/29eef2076b607c7700a18ec81e9b81edfaa94f22) · [paths](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/29eef2076b607c7700a18ec81e9b81edfaa94f22/mineai/local_terms.py)

### Validation and limitations

Local: 336 passed (offscreen Qt, mocked HTTP). No Windows EXE, live provider or in-game verification. Model listings do not guarantee inference access. FTB Evolution 1.42.0: mock replay only.

### Full changelog

[Candidate: BETAv17 → BETAv18](https://github.com/LifeViwer/MineAI-Modpack-Translator/compare/9f91189ee0a759df50e5fb0d96d0c05750d10feb...d921415d402449a5d6ddec3c0b27f572d12392b6)

## BETAv17 development

**Status:** merged into `main` through [`144c2da`](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/144c2da96f65b128890426aef26dca466bd61549) on 2026-12-31. This is a development summary of PRs #25–#30, not a published release or a complete historical changelog.

### Highlights

- Use the Qt desktop translator with a pinned FormatKit SDK subset, and opt into Vanilla/Forge legacy JAR translations via `MINEAI_FORMATKIT_LEGACY_LANG=1`. ([PR #25](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/25) · [commit `e63bed9`](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/e63bed92ef0f47b82c564eec3dec45287b629a1b) · [`main_window.py`](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/e63bed92ef0f47b82c564eec3dec45287b629a1b/mineai/gui_qt/main_window.py) · [`legacy_lang.py`](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/e63bed92ef0f47b82c564eec3dec45287b629a1b/mineai/processors/legacy_lang.py))
- Create and compare source locale snapshots across modpack versions without reusing translations automatically. The CLI covers English asset JSON in ZIP/JAR files and directly embedded JARs. ([PR #28](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/28) · [commit `7fcc49f`](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/7fcc49fa6151f9cd47ba9df367789d449614879d) · [`snapshots.py`](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/7fcc49fa6151f9cd47ba9df367789d449614879d/mineai/snapshots.py))
- Reuse explicitly human-approved plain JAR locale translations via persistent SQLite memory, disabled by default; ambiguous or invalid entries are not accepted automatically. ([PR #29](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/29) · [commit `9ad170f`](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/9ad170fec36feb7b8e5182c1a19323e2df4a6264) · [`approved_memory.py`](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/9ad170fec36feb7b8e5182c1a19323e2df4a6264/mineai/approved_memory.py))

### Changes

- Expose standalone translation-entry, SQLite memory and XLIFF APIs through the vendored SDK; translating does not automatically access that memory. ([PR #27](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/27) · [commit `e269901`](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/e2699017a5c363332ba0158fc3660a30b67b56aa) · [`translation_memory.py`](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/e2699017a5c363332ba0158fc3660a30b67b56aa/mineai_formatkit/translation_memory.py) · [`xliff.py`](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/e2699017a5c363332ba0158fc3660a30b67b56aa/mineai_formatkit/xliff.py))
- Add Russian glossary hints for common Minecraft labels and mod-specific context, plus yellow advisory warnings for possible mismatches, including cache hits. Warnings do not rewrite or reject a translation. ([PR #30](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/30) · [commit `144c2da`](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/144c2da96f65b128890426aef26dca466bd61549) · [`glossary.py`](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/144c2da96f65b128890426aef26dca466bd61549/mineai/engines/glossary.py) · [`service.py`](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/144c2da96f65b128890426aef26dca466bd61549/mineai/engines/service.py))

### Fixes

- Isolate local LLM cache reuse by model and prompt context, retry invalid translation keys and distinguish terminal outcomes from retries and cache hits in the log. ([PR #26](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/26) · [commit `3351932`](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/3351932ed02d3b06486edc3b4c58d44154c1edf1) · [`service.py`](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/3351932ed02d3b06486edc3b4c58d44154c1edf1/mineai/engines/service.py))
- Treat English-to-Russian dictionary entries as hints rather than unconditional replacements, protecting technical names such as AE2 and placeholders. ([PR #30](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/30) · [commit `144c2da`](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/144c2da96f65b128890426aef26dca466bd61549) · [`text_processing.py`](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/144c2da96f65b128890426aef26dca466bd61549/mineai/text_processing.py))

### Validation and limitations

- [PR #30](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/30) reports 293 tests run, 8 skipped, no failures with mocked providers. The local service at `localhost:5001` was unavailable.
- The [#29 offline FTB Evolution 1.42.0 check](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/29) reported 379 pending entries without approved memory and 378 with one approved entry across both runs. No second real archive was available; version differences and JAR update behavior were tested synthetically in [#28](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/28) and [#29](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/29).
- [#25](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/25) reports offline FTB export with identical output bytes on replay and no second-pass calls; no live paid provider or in-game certification was claimed. No signed release is certified by these PR results.

**Development comparison:** [PR #25 through #30](https://github.com/LifeViwer/MineAI-Modpack-Translator/compare/d71b15c016adef5adfcb2835ac415bdc646a72af...144c2da96f65b128890426aef26dca466bd61549).
