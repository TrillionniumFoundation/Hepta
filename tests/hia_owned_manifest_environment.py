"""Test-only scopes that own HIA manifest selectors and no other variables."""
from contextlib import contextmanager


def _owns_manifest_selector(key):
    return isinstance(key, str) and key.startswith("HEPTA_HIA_") and key.endswith("_MANIFEST")


@contextmanager
def owned_manifest_environment(environment, updates=None, *, replace_owned=False):
    """Update owned selectors, or explicitly replace their entire namespace.

    Inspect key names before retrieving owned values. Reject every invalid
    update key before reading any update value or touching the environment.
    On exit restore the original owned namespace, including after a body or
    application exception. Unrelated entries are never read, written or cleared.
    As with the real environment, successful cleanup requires a writable mapping.
    """
    if type(replace_owned) is not bool:
        raise ValueError("replace_owned must be an explicit boolean")
    update_keys = () if updates is None else tuple(updates)
    if any(not _owns_manifest_selector(key) for key in update_keys):
        raise ValueError("only owned HIA manifest selectors may be updated")
    replacements = {key: updates[key] for key in update_keys}
    owned_keys = tuple(key for key in environment if _owns_manifest_selector(key))
    saved = {key: environment[key] for key in owned_keys}
    try:
        if replace_owned:
            for key in owned_keys:
                del environment[key]
        for key, value in replacements.items():
            environment[key] = value
        yield
    finally:
        current_owned = tuple(key for key in environment if _owns_manifest_selector(key))
        for key in current_owned:
            del environment[key]
        for key, value in saved.items():
            environment[key] = value
