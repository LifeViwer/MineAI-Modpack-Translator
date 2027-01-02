# MineAI Modpack Translator

[Русский](README_RU.md) · [Changelog](CHANGELOG.md) · [Windows builds](https://github.com/LifeViwer/MineAI-Modpack-Translator/actions/workflows/tests.yml)

A desktop app for translating English resources in **Minecraft Java Edition** instances. It reads mod JARs and loose resources, sends selected strings to a translation engine, and writes localized files and packs. Test on a **copy** of an installed instance, not a launcher export ZIP or a live server. Back up `config`, `kubejs` and existing translations first: loose files can be written outside the pack.

## 10.0.0 - BETAv18

- **GUI (P2.3):** Russian LLM hints now distinguish Minecraft and mod-specific terms. Semantic checks can reject translations.
- **Experimental tools, not GUI controls:** P2.0 exposes transport, SQLite memory and XLIFF through the FormatKit Python API. Use the source CLI to compare English locale keys (P2.1) or approve translations (P2.2). Set `MINEAI_APPROVED_TM` before launch to reuse eligible exact matches before the machine cache.

Use the resource selector to choose a local installation or a matching en_us.json and target locale folder. Priority: MINEAI_MC_LANG_DIR, manual folder, selected game folder, default installation. Check the detected version (latest installed may differ from your pack) and term count. User terms take priority. No bundled game files or downloads. Bypass the translation cache in the GUI for a clean test. Review warnings manually.

OpenAI-compatible requests in OpenRouter mode use 10 s connect / 300 s read timeouts. Stop does not interrupt an active socket read. Cache hits and preserved strings count toward progress; fallback is not another completed row. The analyzer counts resources before queue filtering.

## Run the Windows build

Use 64-bit Windows 10/11 with write access to the instance. Sign in to GitHub, open a successful **Tests** run for the desired commit and download **MineAI-Translator-BETAv18.3-Windows** under **Artifacts**. Extract the ZIP to a writable folder and run `MineAI_Translator.exe`. No Python installation is needed. Artifacts expire after 14 days; build from source if unavailable. This is a test build, not a signed release.

## First translation

1. Close Minecraft. Select the copied instance root, e.g. `D:\Games\TestPack`, containing `mods/`, `config/`, `kubejs/` or `defaultconfigs/`. Select the exact Minecraft version and target language (for example Russian).
2. Choose Google for a small online test without a key, or configure DeepL / OpenRouter in settings with the corresponding API key. For OpenRouter choose a model. For local generation configure KoboldCPP and a compatible model. Disable Google fallback for local-only work. Remote providers receive text and may bill you. Keep `settings.ini` private.
3. Start with **Mods (.jar)** and a new pack name. Review the log before adding books, manuals or quests (FTB / KubeJS / SNBT). Check a sample containing formatting codes and placeholders. Rejected or unsupported text can remain English.
4. Open **Options → Resource Packs** in Minecraft. Enable `resourcepacks/<name>.zip`, move it above conflicting packs and select the target game language. For another instance copy the ZIP without extracting it. Data packs under `config/openloader/data/` need a compatible loader such as OpenLoader; these are not client resource packs.
5. Run again from the same writable directory to reuse `cache.json` and `ai_cache.json`. Use `dictionary.json` for terminology. Check the newest output name: existing ZIPs may cause a numbered filename.

## Local LLM tests

Start the local server on `localhost:5001` with one model listed by `/v1/models`. Restart the job after switching models. Ambiguous model IDs disable disk reuse for that service. Cache entries are isolated by engine, model, prompt, context, language and source including protected tokens. Old unscoped entries remain on disk but are not trusted as model-specific results.

For an in-memory run use PowerShell: `$env:MINEAI_CLEAN_CACHE='1'; .\MineAI_Translator.exe`. Remove the variable before restarting for normal caching. To supply Russian hints set `MINEAI_MC_LANG_DIR` to a directory with matching `en_us.json` and `ru_ru.json` from your game version. Up to 12 relevant terms are sent with the batch; English → Russian entries in `dictionary.json` take priority. Hints do not guarantee inflection. Without game files translation still works.

Russian LLM hints include common Minecraft labels (e.g. `Horse Egg → Яйцо лошади`) and mod-specific terms (`Shaft → Вал` only in the Create mod context). English → Russian dictionary entries are hints, not search-and-replace rules. For English → Russian, semantic checks can reject a candidate, including a cache hit, for issues such as the wrong material or mismatched inflections. A rejected cache hit goes back for translation. With retries enabled, OpenRouter and Kobold can retry rejected translations with the rejection reason. Review other warnings manually: checks can miss errors or flag valid wording.

Known mod names and technical shortcuts are kept. Blank continuations and their preceding lines are retried separately. The log separates engine results, fallback, cache, preserved originals and failures. Retries are additional requests, not additional lines.

## Compatibility and limits

Pack presets: 1.12.2, 1.16.5, 1.18.2, 1.19.2, 1.19.4, 1.20.1, 1.20.4, 1.20.6, 1.21.1. The scanner uses resource paths, not a Forge, NeoForge or Fabric runtime. A preset does not guarantee every loader/mod combination. No Bedrock support.

The embedded [FormatKit 0.2.0 subset](https://github.com/LifeViwer/MineAI-FormatKit/tree/3b07f06dab5806bd5368e8a30bfe995f982e1097) handles selected locale JSON, Patchouli, Modonomicon, IE manuals and other supported paths. Translation plans protect tokens and check reconstructed content. For optional 1.12.2 `.lang` support launch from PowerShell with `$env:MINEAI_FORMATKIT_LEGACY_LANG='1'; .\MineAI_Translator.exe`. Only explicit `#PARSE_ESCAPES` enables Forge Properties rules. Ambiguous sources and existing targets are skipped. Do not install a second SDK over `mineai_formatkit/`.

Nothing found? Check the instance root and English source files. Missing output? Check write permissions, selected scopes, pack priority and the log. For authentication or quota errors verify the provider, key and model before retrying. Do not share settings or unredacted logs.

## Optional source snapshots (source checkout)

```
python -m mineai.snapshots save old.zip old.json
python -m mineai.snapshots save new.zip new.json
python -m mineai.snapshots compare old.json new.json
```

Run from the repository root. Only FormatKit units in `assets/<namespace>/lang/en_us.json` inside a ZIP/JAR or its direct JAR members count (16 MiB per locale, 256 MiB per embedded JAR). No manifest downloads, books, config or quest files. Archives are read-only; save atomically replaces only a valid snapshot. No translations are stored or reused.

Compare prints JSON counts and `[resource, key]` pairs. JAR names and outer folders do not matter. FormatKit source hashes include protected markers (`modified` vs `unchanged`). A rename is `removed` + `new`. Colliding or unstable keys are `ambiguous` even on one side; invalid inputs rejected by the parser abort the run.

## Source and build

Use a clean Python 3.10 virtual environment and a desktop with Qt support. From the project root:

```sh
python -m pip install -r requirements.txt
python translator.py
python -m unittest discover -s tests -v
```

On Windows run `build.bat` from the activated environment. It installs PyInstaller and creates `dist\MineAI_Translator.exe`. CI tests Linux and Windows and checks the packaged window at startup. Building requires network access to Python packages, not a translation API key.

## Optional approved translation memory (source checkout)

Off by default. From the repository root, preview a key in `C:\Minecraft\mods\demo-1.jar`. Review the source and protected fragments, replace `HASH` with the printed source hash, and preserve the numbered markers exactly. Repeat `--approve` to correct a translation. Use a separate trusted local database; it contains plain text. PowerShell example:

```powershell
python -m mineai.approved_memory approved.db C:\Minecraft demo-1.jar assets/demo/lang/en_us.json ru_ru greeting
python -m mineai.approved_memory approved.db C:\Minecraft demo-1.jar assets/demo/lang/en_us.json ru_ru greeting --approve HASH "Привет [#0#]"
$env:MINEAI_APPROVED_TM = (Resolve-Path approved.db).Path
python translator.py
```

Only pending plain FormatKit strings in JAR `assets/<namespace>/lang/en_us.json` qualify. Exact matches survive JAR renames and bypass the machine cache and engine. Locale, resource, key, context, source and protected tokens must match. Duplicate providers/aliases and invalid entries fall back to normal processing. Logs show hits, misses, ambiguous and rejected strings. Machine translations never update approvals. For a clean test, run `Remove-Item Env:MINEAI_APPROVED_TM -ErrorAction SilentlyContinue` before starting; existing machine caches and settings remain in effect.

## Licensing

[FormatKit](mineai_formatkit/LICENSE) is MIT-licensed. This checkout does not specify a separate license for the Translator as a whole; do not assume the SDK license covers it. Mod resources remain subject to their own terms.
