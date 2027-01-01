"""Russian prompt hints; only supported local and user terms enter prompts."""
import hashlib
import json
from functools import lru_cache

from mineai.local_terms import local_terms, selected_hints
from mineai.translation_quality import term_conflict as suspicious_term


def glossary(context='', source=None):
    source = source or local_terms()
    return _load(source.digest, context.casefold() == 'create', source)


@lru_cache(maxsize=2)
def _load(digest, is_create, source):
    terms = source.terms.copy()
    if is_create:
        terms.setdefault('shaft', 'Вал')
        terms.setdefault('cogwheel', 'Шестерня')
    for mob, name, genitive in (
        ('cod', 'Треска', 'трески'), ('pig', 'Свинья', 'свиньи'),
        ('horse', 'Лошадь', 'лошади'), ('silverfish', 'Чешуйница', 'чешуйницы'),
        ('cave spider', 'Пещерный паук', 'пещерного паука'),
    ):
        if terms.setdefault(mob, name).casefold() == name.casefold():
            terms.setdefault(mob + ' egg', 'Яйцо ' + genitive)
    terms.setdefault('iron ingot', 'Железный слиток')
    terms.setdefault('diamond', 'Алмаз')
    return terms, hashlib.sha256(json.dumps((digest, terms)).encode()).hexdigest()



def hints(payload, context='', source=None):
    source = source or local_terms()
    selected = selected_hints(payload, glossary(context, source)[0], source.overrides)
    if not selected:
        return ''
    return ('Термины: используй только перевод справа, склоняй по контексту. '
            'Не копируй стрелки и словарные пары в ответ. Для Egg используй родительный падеж. '
            + selected + '\n')
