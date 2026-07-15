"""Token counting with a graceful fallback when tiktoken isn't installed."""

from __future__ import annotations

_ENCODER = None
_TRIED_TIKTOKEN = False


def _get_encoder():
    global _ENCODER, _TRIED_TIKTOKEN
    if _TRIED_TIKTOKEN:
        return _ENCODER
    _TRIED_TIKTOKEN = True
    try:
        import tiktoken  # type: ignore

        _ENCODER = tiktoken.get_encoding("cl100k_base")
    except Exception:
        _ENCODER = None
    return _ENCODER


def count_tokens(text: str) -> int:
    """Return an estimated token count for `text`.

    Uses tiktoken's cl100k_base encoding when available (accurate for GPT-4
    class models and a very close approximation for Claude). Falls back to a
    character-based heuristic (~4 chars/token) so the tool works with zero
    required dependencies.
    """
    if not text:
        return 0
    encoder = _get_encoder()
    if encoder is not None:
        try:
            return len(encoder.encode(text, disallowed_special=()))
        except Exception:
            pass
    # Heuristic fallback: ~4 characters per token for typical source code
    # and English prose. This is intentionally conservative (slightly
    # over-counts) so budget checks stay on the safe side.
    return max(1, len(text) // 4)


def using_precise_counting() -> bool:
    return _get_encoder() is not None
