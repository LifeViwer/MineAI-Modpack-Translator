"""Opt-in Java 1.12.2 Vanilla and explicitly marked Forge language files."""
from __future__ import annotations

from collections import Counter
import re
from typing import Mapping

from .core import TranslationPlan, TranslationUnit, ValidationError
from .forge_lang import has_parse_escapes
from .minecraft_lang import MinecraftLangJsonAdapter
from .properties import escape, property_values


# Vanilla normalizes numeric formats even at the last % of a run of %% pairs.
_NUMERIC_OVERLAP = re.compile(r'(?<!%)(?:%%)+(?:[0-9]+\$)?[0-9.]*[df]')
_NUMERIC = re.compile(r'%([0-9]+\$)?[0-9.]*[df]')
_KEY = re.compile(r'[A-Za-z0-9_.-]+(?::[A-Za-z0-9_.-]+)*')


def _entries(source: str, enhanced: bool) -> list[tuple[str, str, int, int]]:
    if enhanced:
        try:
            return list(property_values(source))
        except ValueError as exc:
            raise ValidationError('Invalid Java Properties escape') from exc
    entries = []
    for line in re.finditer(r'[^\r\n]+', source):
        raw = line.group()
        if raw.startswith('#'):
            if raw.strip().lower() in ('#parselang', '#parse_lang'):
                raise ValidationError('Unsupported legacy directive')
            continue
        if '\\' in raw or '\x00' in raw or raw.startswith('\ufeff'):
            raise ValidationError('Ambiguous legacy dialect')
        key, sep, value = raw.partition('=')
        if sep:
            entries.append((key, value, line.end() - len(value), line.end()))
    return entries


class _LegacyControls(MinecraftLangJsonAdapter):
    _extra_controls = (_NUMERIC, re.compile(r'[\t\f]'))


class LegacyLangAdapter:
    name = 'minecraft-legacy-lang'
    _controls = _LegacyControls()

    def _technical(self, value: str, enhanced: bool) -> tuple:
        # Forge returns before Locale's numeric replacement. Check both raw
        # tokens and what Vanilla's formatter sees after normalization.
        runtime = value if enhanced else _NUMERIC.sub(r'%\1s', value)
        return self._controls._protect(value)[1], self._controls._protect(runtime)[1]

    def matches(self, path: str) -> bool:
        relative = path.removeprefix('overrides/')
        if relative in ('resources/contenttweaker/lang/en_us.lang', 'config/gendustry/bees.en_US.lang'):
            return True
        return bool(re.fullmatch(r'assets/[a-z0-9_][a-z0-9_.-]*/lang/en_us\.lang', path))

    def target_path(self, path: str, target_locale: str) -> str:
        if not self.matches(path) or not re.fullmatch('[a-z]{2}_[a-z]{2}', target_locale):
            raise ValueError('Unsupported legacy locale path')
        if path.endswith('bees.en_US.lang'):
            language, region = target_locale.split('_')
            return path.removesuffix('en_US.lang') + f'{language}_{region.upper()}.lang'
        return path.removesuffix('en_us.lang') + target_locale + '.lang'

    def prepare(self, path: str, source_text: str) -> TranslationPlan:
        if not self.matches(path):
            raise ValueError('Unsupported legacy source')
        enhanced = has_parse_escapes(source_text)
        entries = _entries(source_text, enhanced)
        counts = Counter(key for key, *_ in entries)
        units = []
        for key, value, start, end in entries:
            if counts[key] != 1 or key.startswith('language.') or not _KEY.fullmatch(key):
                continue
            text = value
            if not enhanced:
                text = value.strip()
                start += len(value) - len(value.lstrip())
                if len(text) >= 2 and text[0] in ('"', "'") and text.endswith(text[0]):
                    inner = text[1:-1]
                    start += 1 + len(inner) - len(inner.lstrip())
                    text = inner.strip()
                end = start + len(text)
            if not text.strip() or _NUMERIC_OVERLAP.search(text):
                continue
            if re.search(r'[\ud800-\udfff]', text):
                continue  # Masking a format token must not hide an unpaired surrogate.
            masked, protected = self._controls._protect(text)
            if enhanced and has_parse_escapes(source_text[start - 1:end]):
                continue  # Physical directives can also be continuation content.
            visible = masked if enhanced else text
            if '%' in masked or '§' in masked or not visible.isprintable():
                continue
            units.append(TranslationUnit(id='key:' + key, text=masked, start=start,
                                         end=end, kind='legacy-lang-value',
                                         context=key, protected=protected))
        if not units:
            raise ValidationError('No unambiguous legacy values')
        return TranslationPlan(path, source_text, tuple(units))

    def apply(self, plan: TranslationPlan, translations: Mapping[str, str]) -> str:
        if translations.keys() - plan.by_id().keys():
            raise ValidationError('Unknown legacy unit')
        source = plan.source_text
        enhanced = has_parse_escapes(source)
        entries = _entries(source, enhanced)
        originals = {key: (value, start) for key, value, start, _ in entries}
        changes = {}
        parts = []
        cursor = 0
        for unit in plan.units:
            text = translations.get(unit.id, unit.text)
            if text == unit.text:
                continue  # Preserve original escape spelling and physical layout.
            if not isinstance(text, str) or not text.strip() or '%' in text or '§' in text:
                raise ValidationError('Unsafe legacy value')
            if not text.isprintable() or (not enhanced and ('\\' in text or text.strip() != text)):
                raise ValidationError('Unsafe legacy value')
            value = self._controls._restore_protected(unit, text)
            original, start = originals[unit.context]
            if enhanced:
                encoded = escape(value)
                if has_parse_escapes(encoded) and source[unit.start - 1] in '\r\n':
                    raise ValidationError('Injected legacy directive')
                expected = value
            else:
                if value[0] in ('"', "'") and value.endswith(value[0]):
                    raise ValidationError('Ambiguous quote wrapper')
                encoded = value
                expected = original[:unit.start - start] + value + original[unit.end - start:]
            if (_NUMERIC_OVERLAP.search(expected)
                    or self._technical(original, enhanced) != self._technical(expected, enhanced)):
                raise ValidationError('Changed legacy controls')
            changes[unit.context] = expected
            parts.extend((source[cursor:unit.start], encoded))
            cursor = unit.end
        if not changes:
            return source
        result = ''.join(parts) + source[cursor:]
        if has_parse_escapes(result) != enhanced:
            raise ValidationError('Changed legacy dialect')
        expected_entries = [(key, changes.get(key, value)) for key, value, *_ in entries]
        if [(k, v) for k, v, *_ in _entries(result, enhanced)] != expected_entries:
            raise ValidationError('Changed legacy structure or decoded values')
        return result
