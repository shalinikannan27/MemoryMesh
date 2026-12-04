import os
import time


class GeminiUnavailableError(RuntimeError):
    """Raised when Gemini and its configured fallback cannot answer a request."""


def _is_retryable(error: Exception) -> bool:
    for attribute in ("code", "status_code"):
        value = getattr(error, attribute, None)
        try:
            if int(value) in (429, 503):
                return True
        except (TypeError, ValueError):
            pass
    return False


def generate_with_fallback(client, *, contents: str, config=None):
    primary = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
    fallback = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-3.5-flash")
    last_error = None

    for attempt in range(4):
        try:
            return client.models.generate_content(
                model=primary, contents=contents, config=config
            )
        except Exception as error:
            last_error = error
            if not _is_retryable(error):
                break
            if attempt < 3:
                time.sleep(0.25 * (2 ** attempt))

    if fallback and fallback != primary:
        try:
            return client.models.generate_content(
                model=fallback, contents=contents, config=config
            )
        except Exception as error:
            last_error = error

    raise GeminiUnavailableError(
        "Gemini is temporarily unavailable. Please try again in a moment."
    ) from last_error