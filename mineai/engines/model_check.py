"""Read-only provider checks; never send a completion or return provider errors."""
from urllib.parse import urlsplit

import requests

from mineai.constants import OPENROUTER_API


def check_model(api_url: str, api_key: str, model: str) -> str:
    def get_data(path):
        response = requests.get(base + path, headers={'Authorization': f'Bearer {api_key}'},
                                timeout=(4, 8), allow_redirects=False)
        if response.status_code in (401, 403):
            raise PermissionError
        if response.status_code != 200:
            raise ValueError
        return response.json()['data']

    try:
        url = urlsplit(api_url.strip() or OPENROUTER_API)
        suffix = '/chat/completions'
        path = url.path.rstrip('/')
        if (url.scheme not in ('http', 'https') or not url.hostname or url.username is not None
                or url.query or url.fragment or not path.endswith(suffix)):
            return 'unsupported'
        base = url._replace(path=path[:-len(suffix)]).geturl()
        if url.hostname == 'openrouter.ai':
            # The public catalogue alone does not authenticate the key.
            if url.scheme != 'https' or path != '/api/v1/chat/completions':
                return 'unsupported'
            key = get_data('/key')
            if not isinstance(key, dict) or not key.get('label'):
                return 'failed'
            models = get_data('/models/user')
        else:
            models = get_data('/models')
        if not isinstance(models, list):
            return 'failed'
        if any(isinstance(item, dict) and item.get('id') == model for item in models):
            return 'connected' if url.hostname == 'openrouter.ai' else 'listed'
        return 'missing'
    except PermissionError:
        return 'denied'
    except (requests.RequestException, ValueError, TypeError, KeyError):
        return 'failed'
