"""PyNetLab: a lightweight visual network topology and simulation lab."""

__version__ = "1.0.0a1.post1"



def display_version(version=None):
    """Convert a package prerelease version into a readable release label."""
    import re
    version = __version__ if version is None else version
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(a|b|rc)(\d+)(?:\.post(\d+))?", version)
    if not match:
        return version
    major, minor, patch, stage, number, update = match.groups()
    base = f"{major}.{minor}" if patch == "0" else f"{major}.{minor}.{patch}"
    phase = {"a": "Alpha", "b": "Beta", "rc": "RC"}[stage]
    return f"{base} {phase} {number}" + (f" Update {update}" if update else "")
