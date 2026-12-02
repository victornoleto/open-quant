

def reject_unsupported(tool: str, source: dict, defaults: dict) -> None:
    """Options the engine does not implement: any value other than the default raises, so an ignored option never
    turns into a silent number. `None` and empty containers count as "not set"."""
    for key, default in defaults.items():
        value = source.get(key, default)
        if value != default and value not in (None, "", [], {}):
            raise NotImplementedError(f"{tool}: option {key}={value!r} is not supported (only {default!r})")
