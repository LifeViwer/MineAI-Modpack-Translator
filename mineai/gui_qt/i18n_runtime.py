"""Localized dynamic strings used by readiness and dashboard metrics."""

from __future__ import annotations

from mineai.gui_qt.i18n import translator


_TEXT = {
    "ru": {
        "stats.unclassified": " · Без категории: {count}",
        "stats.breakdown": "Кэш / память переводов: {cache} · Оригинал сохранён: {protected} · Из успешных через резервный перевод: {fallback}",
        "stats.accounting": "Очередь учитывает фильтры, поэтому может отличаться от анализа. Дубликаты считаются по исходным ключам. Пропущенные до очереди и отменённые до обработки строки не считаются ошибками.",
        "engine.local": "Локальный ИИ",
        "probe.button": "Проверить",
        "probe.unconfigured": "Не настроено",
        "probe.configured": "Настроено",
        "probe.checking": "Проверка подключения…",
        "probe.connected": "Подключено",
        "probe.listed": "Модель найдена, ключ не проверен",
        "probe.missing": "Модель не найдена",
        "probe.denied": "Доступ запрещён",
        "probe.failed": "Ошибка подключения",
        "probe.unsupported": "Проверка URL не поддерживается",
        "ready.google": "Google готов",
        "ready.deepl": "DeepL API настроен",
        "ready.deepl_missing": "Не указан API-ключ DeepL",
        "ready.openrouter_key": "Не указан ключ OpenRouter",
        "ready.openrouter_model": "Не выбрана модель OpenRouter",
        "ready.local_model": "Не выбрана локальная GGUF-модель",
        "ready.local_unavailable": "Файл GGUF-модели недоступен",
        "ready.unknown": "Неизвестный движок",
        "stats.processed_share": "{percent:.1f}% от обработанных",
        "stats.done": "готово",
        "stats.remaining_lines": "≈ {count} строк",
        "stats.rate": "{rate:.0f} строк/мин",
    },
    "en": {
        "stats.unclassified": " · Unclassified: {count}",
        "stats.breakdown": "Cache / TM: {cache} · Preserved: {protected} · Fallback successes: {fallback}",
        "stats.accounting": "Queue filters can make the total differ from analysis. Duplicates count by source key. Entries skipped before queuing or cancelled before processing are not errors.",
        "engine.local": "Local AI",
        "probe.button": "Check",
        "probe.unconfigured": "Not configured",
        "probe.configured": "Configured",
        "probe.checking": "Checking…",
        "probe.connected": "Connected",
        "probe.listed": "Model listed, key unverified",
        "probe.missing": "Model not listed",
        "probe.denied": "Access denied",
        "probe.failed": "Connection failed",
        "probe.unsupported": "Unsupported check URL",
        "ready.google": "Google ready",
        "ready.deepl": "DeepL API configured",
        "ready.deepl_missing": "DeepL API key is missing",
        "ready.openrouter_key": "OpenRouter key is missing",
        "ready.openrouter_model": "OpenRouter model is not selected",
        "ready.local_model": "Local GGUF model is not selected",
        "ready.local_unavailable": "GGUF model file is unavailable",
        "ready.unknown": "Unknown engine",
        "stats.processed_share": "{percent:.1f}% of processed",
        "stats.done": "done",
        "stats.remaining_lines": "≈ {count} lines",
        "stats.rate": "{rate:.0f} lines/min",
    },
}


def tr(key: str, **kwargs) -> str:
    language = translator.language if translator.language in _TEXT else "ru"
    template = _TEXT[language].get(key, _TEXT["ru"].get(key, key))
    return template.format(**kwargs) if kwargs else template
