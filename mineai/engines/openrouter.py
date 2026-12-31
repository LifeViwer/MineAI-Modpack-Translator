import logging
import time
from dataclasses import replace
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit
import requests
from mineai.constants import OPENROUTER_API
from mineai.engines.http_retry import RequestCancelled, request_error, request_with_retry
from mineai.engines.llm_v2 import BatchLlmEngine

logger = logging.getLogger(__name__)

def endpoint_label(api_url: str) -> str:
    try:
        host = urlsplit(api_url.strip() or OPENROUTER_API).hostname
    except ValueError:
        host = None
    if host == "openrouter.ai":
        return "OpenRouter"
    if host in ("localhost", "127.0.0.1", "::1"):
        return "OpenAI-compatible (local)"
    return "OpenAI-compatible"


class OpenRouterEngine(BatchLlmEngine):
    def __init__(
        self, api_key: str, model: str, *, api_url: str = OPENROUTER_API,
        prompt_type: str = "mods", mode: str = "safe", context: str = "",
        site_url: str = "", app_name: str = "MineAI Translator", retries: int = 3,
    ) -> None:
        self.api_url = api_url.strip() or OPENROUTER_API
        self.api_key = api_key.strip()
        self.model = model.strip()
        self.site_url = site_url.strip()
        self.app_name = app_name.strip() or "MineAI Translator"
        self._should_continue = None
        self._on_log = None
        super().__init__(
            mode=mode, context=context, prompt_type=prompt_type,
            call_api=self._request, label=endpoint_label(self.api_url), retries=retries,
        )

    def translate_batch(self, items, target_lang, callbacks):
        # Do not multiply exhausted HTTP attempts by per-key model retries.
        self._transport_failed = False

        def running():
            callbacks.wait_if_paused()
            return not self._transport_failed and callbacks.should_run()

        self._should_continue = running
        self._on_log = callbacks.on_log
        try:
            return super().translate_batch(items, target_lang, replace(callbacks, should_run=running))
        except RequestCancelled:
            return {}
        finally:
            self._should_continue = None
            self._on_log = None

    def _headers(self) -> dict[str, str]:
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        if self.site_url: headers["HTTP-Referer"] = self.site_url
        if self.app_name: headers["X-Title"] = self.app_name
        return headers

    def _request(self, prompt: str, max_tokens: int, on_log=None) -> str | None:
        active_log = on_log or self._on_log

        def openrouter_delay(attempt: int, exc: Exception) -> float:
            if isinstance(exc, requests.HTTPError) and exc.response is not None:
                retry_after = exc.response.headers.get("Retry-After")
                if retry_after:
                    try:
                        if retry_after.isdecimal():
                            return float(int(retry_after))
                        return max(0.0, parsedate_to_datetime(retry_after).timestamp() - time.time())
                    except (ValueError, TypeError, OverflowError, OSError):
                        pass
                if exc.response.status_code == 429:
                    return 15.0 * attempt
            return 4.0 * attempt

        try:
            response = request_with_retry(
                lambda: requests.post(
                    self.api_url, headers=self._headers(),
                    json={"model": self.model, "messages": [{"role": "user", "content": prompt}],
                          "temperature": 0.1, "repetition_penalty": 1.0, "max_tokens": max_tokens},
                    timeout=(10, 300),
                ),
                operation=self.label,
                attempts=4,
                on_log=active_log,
                delay_func=openrouter_delay,
                should_continue=self._should_continue,
            )
        except RequestCancelled:
            raise
        except requests.RequestException as exc:
            self._transport_failed = True
            if active_log:
                active_log(f"❌ {self.label}: {request_error(exc)}", "red")
            return None

        try:
            content = response.json()["choices"][0]["message"]["content"]
            if not isinstance(content, str) or not content.strip():
                raise ValueError
        except (KeyError, IndexError, TypeError, ValueError):
            if active_log:
                active_log(f"⚠️ {self.label}: неверный JSON или пустой ответ", "yellow")
            else:
                logger.warning("%s: invalid JSON response or missing content", self.label)
            return None

        return content.strip()
