"""Opt-in legacy JAR locales. Never guess a dialect or overwrite a target."""
import os

from mineai_formatkit import LegacyLangAdapter


_ADAPTER = LegacyLangAdapter()


def matches(path: str) -> bool:
    return (path.startswith('assets/') and path.endswith('.lang')
            and os.getenv('MINEAI_FORMATKIT_LEGACY_LANG') == '1'
            and _ADAPTER.matches(path))


def prepare(archive, item, code):
    path = item.filename
    target = _ADAPTER.target_path(path, code)
    # No certified legacy merge: skip even case variants and duplicate sources.
    names = [name.casefold() for name in archive.namelist()]
    if target.casefold() in names or names.count(path.casefold()) != 1:
        raise ValueError('Existing target or ambiguous source')
    source = archive.read(item).decode('utf-8')
    return target, _ADAPTER.prepare(path, source)


def translate(processor, plan, target_lang, mod_name):
    def validate(unit_id, candidate):
        try:
            _ADAPTER.apply(plan, {unit_id: candidate})
        except ValueError as exc:
            return False, f'FormatKit: {exc}'
        return True, None

    translated = processor.service.translate_dict(
        {unit.id: unit.text for unit in plan.units}, target_lang, processor.callbacks,
        context=mod_name, candidate_validator=validate, preserve_source_structure=True,
    )
    if not processor.state.should_run():
        return None
    output = _ADAPTER.apply(plan, translated)
    if output == plan.source_text:
        raise ValueError('No translated legacy values')
    return output.encode('utf-8')
