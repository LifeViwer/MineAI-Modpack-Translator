import hashlib
import json
import requests
from collections import Counter
import re
from typing import Callable
from mineai.cache import TranslationCache
from mineai.config import ConfigManager
from mineai.constants import DEFAULT_OPENROUTER_MODEL, KOBOLD_MODELS_URL
from mineai.engines.base import EngineCallbacks, EngineItem, TranslationEngine
from mineai.engines.deepl import DeepLEngine
from mineai.engines.google import GoogleEngine
from mineai.engines.llm_v2 import marker_validation_error
from mineai.engines.kobold import KoboldEngine
from mineai.engines.openrouter import OpenRouterEngine
from mineai.language_validation import (
    requires_target_script_marker,
    uses_same_latin_script,
)
from mineai.engines.glossary import glossary, suspicious_term
from mineai.local_terms import local_terms
from mineai.mod_labels import is_mod_label
from mineai.translation_quality import Consistency, semantic_review, structural_error, warnings
from mineai.text_processing import (
    PLACEHOLDER_PATTERN, TERMINOLOGY_FIXES,
    apply_smart_glue,
    is_technical_term,
    mask_protected_fragments,
)

_CJK_PATTERN = re.compile(
    r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff"
    r"\uac00-\ud7af]"
)
_PROMPT_LEAK_MARKERS = (
    "no markers",
    "marker whitelist",
    "strict rules",
    "do not translate",
)


def _source_fingerprint(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _count_fragment(text: str, fragment: str) -> int:
    """Считает вхождения фрагмента; буквенные фрагменты (II, III, RF...) —
    с границами слова, чтобы 'II' не находился внутри 'III'."""
    if re.fullmatch(r"[A-Za-z]{1,4}", fragment):
        pattern = r"(?<![A-Za-z])" + re.escape(fragment) + r"(?![A-Za-z])"
    else:
        pattern = re.escape(fragment)
    return len(re.findall(pattern, text))


def _preserve_original(text: str) -> bool:
    value = text.strip()
    return value in {"Ctrl", "QuarryPlus", "FastTransferLib", "RebornCore", "BetterF3"} or bool(
        re.fullmatch(r"FPS\s*/\s*TPS\s*\(Alt\+F3\)|\[#\d+#\]\s*°[CF]|(?:Alt|Ctrl|Shift)\s*\+\s*\[#\d+#\]|"
                     r"\[#\d+#\]\s*/\s*\[#\d+#\]\s*RF|"
                     r"(?:>\s*)?(?:\[#\d+#\]\s*x\s*\[#\d+#\]|x\s*\[#\d+#\]\s+\[#\d+#\])", value)
    )


def _can_cache_identity(original: str) -> bool:
    """True only for text that is clearly technical and intentionally unchanged."""
    stripped = original.strip()
    if not stripped:
        return False
    if _preserve_original(stripped) or is_technical_term(stripped):
        return True
    if re.fullmatch(r"[A-Z0-9][A-Z0-9+./_:#-]{0,15}", stripped):
        return True
    if stripped.startswith(("{", "[{")) and '"text"' in stripped:
        return True
    return False


def protected_fragment_error(mapping, candidate):
    for fragment, expected_count in Counter(mapping.values()).items():
        actual_count = _count_fragment(candidate, fragment)
        if actual_count != expected_count:
            return (f"изменён защищённый фрагмент {fragment!r}: "
                    f"ожидалось {expected_count}, получено {actual_count}")
    return None


def _validate_candidate(
    item: EngineItem,
    candidate: object,
    target_lang: dict,
) -> tuple[bool, str | None, bool]:
    """Return (accepted, rejection reason, intentional-identity flag)."""
    if not isinstance(candidate, str):
        return False, "ответ не является строкой", False
    if not candidate.strip():
        return False, "получена пустая строка", False
    lowered = candidate.casefold()
    for marker in _PROMPT_LEAK_MARKERS:
        if marker in lowered:
            return False, f"эхо промпта: {marker}", False
    error = protected_fragment_error(item.mapping, candidate)
    if error:
        return False, error, False
    # Imported and cached results bypass the LLM response parser.
    error = marker_validation_error(candidate, item.original) or structural_error(item.original, candidate)
    if error:
        return False, error, False
    same_as_source = candidate.strip() == item.original.strip()
    if same_as_source:
        if target_lang["api"] == "en":
            return True, None, False
        if _can_cache_identity(item.original):
            return True, None, True
        return False, "ответ совпадает с оригиналом", False
    if (
        requires_target_script_marker(target_lang)
        and not re.search(target_lang["regex"], candidate)
    ):
        return False, "нет символов целевого языка", False
    if uses_same_latin_script(target_lang) and _CJK_PATTERN.search(candidate):
        return False, "CJK-символы в латинском переводе", False
    if target_lang["api"] == "ru" and _CJK_PATTERN.search(candidate):
        return False, "CJK-символы в русском переводе", False
    return True, None, False


def model_label(value):
    # Model ids may be remote-controlled or contain private local paths.
    if (isinstance(value, str) and re.fullmatch(r'[\w.-]+(?:/[\w.:-]+)?', value)
            and len(value) <= 96 and not value.lower().startswith(('sk-', 'bearer'))):
        return value
    return 'скрыто'


class TranslationService:
    """Prepares strings, uses cache, delegates to a translation engine."""

    def __init__(
        self,
        engine_name: str,
        cache: TranslationCache,
        config: ConfigManager,
        *,
        google_mode: str = "single",
        ai_mode: str = "safe",
        ai_batch: int = 20,
        ai_provider: str = "local",
    ) -> None:
        self.engine_name = engine_name
        self.cache = cache
        self.mc_version = None
        self.bypass_cache = False
        self.config = config
        self.google_mode = google_mode
        self.ai_mode = ai_mode
        self.ai_batch = ai_batch
        self.ai_provider = ai_provider
        self._quality = Consistency()
        self._bad_quality = Consistency()
        self._term_status = None

    @staticmethod
    def _probe_model():
        try:
            response = requests.get(KOBOLD_MODELS_URL, timeout=2)
            response.raise_for_status()
            models = response.json()["data"]
            if len(models) == 1 and isinstance(models[0]["id"], str):
                return models[0]["id"].strip() or None
        except (requests.RequestException, ValueError, TypeError, KeyError, IndexError):
            pass
        return None

    def _cache_language(self, engine, lang, context, prompt_type, callbacks, digest_terms, local_model=None):
        code = lang["api"]
        if self.engine_name in ("google", "deepl"):
            scope = (lang, context, prompt_type, digest_terms, self.mc_version, TERMINOLOGY_FIXES)
            digest = hashlib.sha256(json.dumps(scope, sort_keys=True).encode()).hexdigest()
            return f"{self.engine_name}:{digest}:{code}"
        if not isinstance(engine, (KoboldEngine, OpenRouterEngine)):
            return code
        from mineai.engines.llm_common import load_prompts
        if isinstance(engine, OpenRouterEngine):
            model = (engine.api_url, engine.model)
        else:
            model = local_model
        scope = (self.engine_name, self.ai_provider, model, self.ai_mode, prompt_type,
                 lang, context, load_prompts(), TERMINOLOGY_FIXES, digest_terms, self.mc_version)
        digest = hashlib.sha256(json.dumps(scope, sort_keys=True).encode()).hexdigest()
        return f"llm3:{digest}:{code}"

    def _build_engine(
        self, context: str = "", prompt_type: str = "mods"
    ) -> TranslationEngine:
        try:
            retries = self.config.getint("AI", "ai_retries")
        except Exception:
            retries = 3
        if self.engine_name == "google":
            return GoogleEngine(
                workers=self.config.getint("GENERAL", "google_workers", 5),
                mode=self.google_mode,
            )
        if self.engine_name == "deepl":
            return DeepLEngine(self.config.get("API", "deepl_key"))
        if self.ai_provider == "openrouter":
            return OpenRouterEngine(
                api_url=self.config.get("OPENROUTER", "api_url"),
                api_key=self.config.get("OPENROUTER", "api_key"),
                model=self.config.get("OPENROUTER", "model")
                or DEFAULT_OPENROUTER_MODEL,
                mode=self.ai_mode,
                context=context,
                prompt_type=prompt_type,
                retries=retries,
                site_url=self.config.get("OPENROUTER", "site_url"),
                app_name=self.config.get("OPENROUTER", "app_name"),
            )
        return KoboldEngine(
            mode=self.ai_mode,
            context=context,
            prompt_type=prompt_type,
            retries=retries,
        )

    def translate_dict(
        self,
        strings: dict[str, str],
        target_lang: dict,
        callbacks: EngineCallbacks,
        *,
        context: str = "",
        prompt_type: str = "mods",
        candidate_validator: Callable[[str, str], tuple[bool, str | None]] | None = None,
        preserve_source_structure: bool = False,
    ) -> dict[str, str]:
        if not strings:
            return {}

        smart_glue = (
            False
            if preserve_source_structure
            else self.config.getboolean("GENERAL", "smart_glue")
        )
        result: dict[str, str] = {}
        pending: dict[str, EngineItem] = {}
        source_owner: dict[str, str] = {}
        aliases: dict[str, list[str]] = {}
        accepted: set[str] = set()
        failure_reasons: dict[str, str] = {}
        cached_count = 0
        imported_count = 0
        deduplicated_count = 0

        def bump(n: int = 1) -> None:
            if callbacks.on_progress:
                callbacks.on_progress(n)

        def metric(name: str, n: int = 1) -> None:
            if callbacks.on_metric:
                callbacks.on_metric(name, n)

        def validate_candidate(
            owner_key: str,
            item: EngineItem,
            text: object,
            *,
            validation_keys: tuple[str, ...] | None = None,
        ):
            # Prefer the format-specific diagnostic; still enforce generic checks.
            if candidate_validator is not None and isinstance(text, str) and text.strip():
                keys = validation_keys or (owner_key,)
                for validation_key in keys:
                    format_ok, format_reason = candidate_validator(validation_key, text)
                    if not format_ok:
                        return (
                            False,
                            format_reason or "нарушена структура формата",
                            False,
                        )
            ok, reason, identity = _validate_candidate(item, text, target_lang)
            if ok and not identity and russian:
                reason = semantic_review(item.original, text, terms)
                if reason:
                    conflict = self._bad_quality.observe((cache_lang, context, prompt_type), item.original, text)
                    if conflict:
                        callbacks.on_log(f'⚠️ {conflict}', 'yellow')
                        metric('warning')
                    return False, reason, False
            return ok, reason, identity

        engine = self._build_engine(context, prompt_type)
        russian = target_lang["api"] == "ru"
        local = local_terms(version=self.mc_version, locale=target_lang.get('file', 'ru_ru'))
        terms, digest = glossary(context if prompt_type == "mods" else "", local) if russian else ({}, local.digest)
        local_engine = isinstance(engine, KoboldEngine)
        model = self._probe_model() if local_engine and not self.bypass_cache else None
        cache_enabled = not self.bypass_cache and (not local_engine or bool(model))
        if local_engine and not self.bypass_cache:
            if model:
                callbacks.on_log(f"Модель: {model_label(model)}", "cyan")
            else:
                callbacks.on_log("Модель не определена однозначно: кеш отключён", "yellow")
        cache_lang = self._cache_language(engine, target_lang, context, prompt_type, callbacks, digest, model)
        if self._term_status != local.status:
            callbacks.on_log(local.status, 'cyan' if local.loaded else 'yellow')
            self._term_status = local.status
        if isinstance(engine, (KoboldEngine, OpenRouterEngine)):
            engine.term_source = local
        rejected = {}

        def check_term(source, translated, origin):
            expected = suspicious_term(terms, source, translated) if terms else None
            if expected:
                metric("warning")
                callbacks.on_log(f"⚠️ Проверьте термин: {source[:120]} → {translated[:120]} (ориентир: {expected})", "yellow")
            scope = (cache_lang, context, target_lang.get('file'), prompt_type)
            conflict = self._quality.observe(scope, source, translated)
            for reason in (*warnings(source, translated), conflict):
                if reason:
                    metric('warning')
                    callbacks.on_log(f'⚠️ {reason}: {source[:120]} → {translated[:120]}', 'yellow')

        def commit(owner_key: str, text: object, source_label: str) -> bool:
            item = pending[owner_key]
            output_keys = tuple(aliases[owner_key])
            ok, reason, identity = validate_candidate(
                owner_key,
                item,
                text,
                validation_keys=output_keys,
            )
            if not ok:
                rejected[owner_key] = reason
                failure_reasons[owner_key] = f"{source_label}: {reason}"
                preview = repr(text)[:120] if text is not None else "None"
                callbacks.on_log(
                    f"❌ Отклонён {item.original[:70]!r}: {reason}; ответ={preview}",
                    "red",
                )
                return False
            assert isinstance(text, str)
            for key in output_keys:
                result[key] = text
            check_term(item.original, text, source_label)
            accepted.add(owner_key)
            if identity:
                if cache_enabled:
                    self.cache.set_identity(cache_lang, item.original)
                metric("protected", len(output_keys))
            else:
                if cache_enabled and "Google" not in source_label:
                    self.cache.set(cache_lang, item.original, text)
                metric("ok", len(output_keys))
                if "Google" in source_label:
                    metric("fallback", len(output_keys))
            dup = f" ×{len(output_keys)}" if len(output_keys) > 1 else ""
            callbacks.on_log(f" > {item.original} -> {text}{dup}", "dim")
            bump(len(output_keys))
            return True

        def apply_engine_result(
            requested: dict[str, EngineItem],
            engine_result: dict[str, str],
            source_label: str,
        ) -> None:
            nonlocal cache_enabled
            if local_engine and cache_enabled and self._probe_model() != model:
                cache_enabled = False
                callbacks.on_log("Модель изменилась или недоступна: запись кеша отключена", "yellow")
            for key, text in engine_result.items():
                if key not in requested or key not in pending:
                    continue
                commit(key, text, source_label)
            for key in requested:
                if key not in engine_result and key not in accepted:
                    failure_reasons[key] = f"{source_label}: движок не вернул результата"

        for key, text in strings.items():
            if not callbacks.should_run():
                break
            callbacks.wait_if_paused()
            if not callbacks.should_run():
                break
            if smart_glue:
                text = apply_smart_glue(text)
            if _preserve_original(text) or (prompt_type == 'mods' and is_mod_label(key, text, context)):
                result[key] = text
                bump()
                metric("protected")
                continue
            masked, mapping = mask_protected_fragments(text)
            item = EngineItem(key=key, original=text, masked=masked, mapping=mapping)

            hit, is_imported = (None, False) if not cache_enabled else self.cache.get(cache_lang, text)
            if hit is not None:
                valid, reason, _id = validate_candidate(key, item, hit)
                if valid:
                    check_term(text, hit, 'import' if is_imported else 'cache')
                    result[key] = hit
                    if is_imported:
                        imported_count += 1
                    else:
                        cached_count += 1
                    bump()
                    metric("protected" if _id else "cached")
                    continue
                callbacks.on_log(
                    f"⚠️ Запись кэша отброшена для {text[:70]!r}: {reason}",
                    "yellow",
                )
                metric("warning")
                if not is_imported:
                    self.cache.discard(cache_lang, text)

            if not masked:
                result[key] = text
                bump()
                metric("protected")
                continue

            fp = _source_fingerprint(text)
            owner = source_owner.get(fp)
            if owner is not None:
                aliases[owner].append(key)
                deduplicated_count += 1
                continue
            source_owner[fp] = key
            aliases[key] = [key]
            pending[key] = item

        if cached_count:
            callbacks.on_log(f"   🗃️ Из кэша: {cached_count}", "gray")
        if imported_count:
            callbacks.on_log(f"   📦 Из ресурс-паков: {imported_count}", "cyan")
        if deduplicated_count:
            callbacks.on_log(
                f"   ♻️ Дедупликация, объединены: {deduplicated_count}", "dim"
            )

        if not pending or not callbacks.should_run():
            return result

        is_ai = self.engine_name not in ("google", "deepl")
        max_chars = self.ai_batch * 100 if is_ai else 999999
        max_ph_per_batch = 20

        batches: list[dict[str, EngineItem]] = []
        cur: dict[str, EngineItem] = {}
        cur_chars = 0
        cur_ph = 0
        for key, item in pending.items():
            tlen = len(item.masked)
            ph = len(PLACEHOLDER_PATTERN.findall(item.masked))
            if is_ai and (ph > 15 or tlen > 800):
                if cur:
                    batches.append(cur)
                    cur, cur_chars, cur_ph = {}, 0, 0
                batches.append({key: item})
                continue
            if is_ai and cur and (
                cur_chars + tlen > max_chars or cur_ph + ph > max_ph_per_batch
            ):
                batches.append(cur)
                cur, cur_chars, cur_ph = {}, 0, 0
            cur[key] = item
            cur_chars += tlen
            cur_ph += ph
            if (not is_ai and len(cur) >= 50) or (
                is_ai and len(cur) >= self.ai_batch
            ):
                batches.append(cur)
                cur, cur_chars, cur_ph = {}, 0, 0
        if cur:
            batches.append(cur)

        for idx, batch in enumerate(batches):
            if not callbacks.should_run():
                break
            if len(batches) > 1:
                callbacks.on_log(
                    f"📦 Пачка {idx+1}/{len(batches)} ({len(batch)} строк)", "blue"
                )
            batch_result = engine.translate_batch(batch, target_lang, callbacks)
            apply_engine_result(batch, batch_result, "основной движок")
            retry = {k: item for k, item in batch.items() if k in rejected and k not in accepted}
            if retry and isinstance(engine, (KoboldEngine, OpenRouterEngine)) and engine.retries and callbacks.should_run():
                metric("retry")
                engine.review_reasons = {k: rejected[k] for k in retry}
                previous_retries = engine.retries
                engine.retries = 0
                try:
                    corrected = engine.translate_batch(retry, target_lang, callbacks)
                    apply_engine_result(retry, corrected, "повторная проверка")
                finally:
                    engine.review_reasons = {}
                    engine.retries = previous_retries

        failed_pending = {k: v for k, v in pending.items() if k not in accepted}
        try:
            use_fallback = self.config.getboolean("AI", "fallback_google")
        except Exception:
            use_fallback = False

        if failed_pending and is_ai and use_fallback and callbacks.should_run():
            callbacks.on_log(
                f"🔄 Fallback: {len(failed_pending)} строк → Google", "cyan"
            )
            ge = GoogleEngine(
                workers=self.config.getint("GENERAL", "google_workers", 5),
                mode=self.google_mode,
            )
            gt = ge.translate_batch(failed_pending, target_lang, callbacks)
            apply_engine_result(failed_pending, gt, "Google fallback")
            got = sum(1 for k in failed_pending if k in accepted)
            if got:
                callbacks.on_log(
                    f"   ✅ Google: {got}/{len(failed_pending)}", "green"
                )
            if got < len(failed_pending):
                not_accepted = len(failed_pending) - got
                suffix = "строка" if not_accepted == 1 else "строк"
                callbacks.on_log(
                    f"   ⚠️ Google: не принято {not_accepted} {suffix}", "yellow"
                )

        if is_ai and use_fallback and callbacks.should_run():
            complex_failed = {
                k: v
                for k, v in pending.items()
                if k not in accepted
                and len(PLACEHOLDER_PATTERN.findall(v.masked)) > 10
            }
            if complex_failed:
                callbacks.on_log(
                    f"🔀 {len(complex_failed)} сложных → Google", "cyan"
                )
                gf = GoogleEngine(
                    workers=self.config.getint("GENERAL", "google_workers", 5),
                    mode="single",
                )
                gr = gf.translate_batch(complex_failed, target_lang, callbacks)
                apply_engine_result(complex_failed, gr, "Google complex fallback")

        for owner_key, item in pending.items():
            if owner_key in accepted:
                continue
            output_keys = aliases[owner_key]
            
            for k in output_keys:
                result[k] = item.original
                
            if not callbacks.should_run():
                continue
                
            reason = failure_reasons.get(owner_key, "нет результата")
            callbacks.on_log(
                f"⚠️ Строка не переведена: {item.original[:90]!r}; {reason}",
                "yellow",
            )
            bump(len(output_keys))
            if owner_key in rejected:
                metric("rejected", len(output_keys))
            metric("failed", len(output_keys))

        if not self.bypass_cache:
            self.cache.save_if_threshold()
        return result
