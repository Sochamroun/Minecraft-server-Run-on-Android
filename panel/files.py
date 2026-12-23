from pathlib import Path

try:
    from . import runtime as rt
except ImportError:
    import runtime as rt


def safe_selected_path(relative="", must_exist=True):
    """Resolve a relative path without allowing traversal or symlink escapes."""
    if not isinstance(relative, str) or Path(relative).is_absolute():
        raise ValueError("Choose a path inside the selected server folder.")
    parts = Path(relative).parts
    if any(part in ("..", "") for part in parts): raise ValueError("Invalid relative path.")
    base = rt.folder.resolve(); candidate = base.joinpath(*parts)
    current = base
    for part in parts:
        current = current / part
        if current.is_symlink(): raise ValueError("Symbolic links are not allowed.")
    if must_exist: candidate = candidate.resolve(strict=True)
    else: candidate = candidate.parent.resolve(strict=True) / candidate.name
    try: candidate.relative_to(base)
    except ValueError: raise ValueError("Paths outside the selected server folder are not allowed.")
    return candidate

def safe_selected_file(relative):
    candidate=safe_selected_path(relative,True)
    if not candidate.is_file() or candidate.is_symlink(): raise ValueError("Selected path is not a regular file.")
    return candidate

def list_server_entries(relative=""):
    directory=safe_selected_path(relative,True)
    if not directory.is_dir() or directory.is_symlink(): raise ValueError("Selected path is not a folder.")
    entries=[]
    for item in directory.iterdir():
        if item.is_symlink(): continue
        try:
            item.resolve(strict=True).relative_to(rt.folder.resolve())
            if item.is_dir(): entries.append({"name":item.name,"path":item.relative_to(rt.folder).as_posix(),"type":"dir"})
            elif item.is_file(): entries.append({"name":item.name,"path":item.relative_to(rt.folder).as_posix(),"type":"file","size":item.stat().st_size})
        except (OSError,ValueError): continue
    return sorted(entries,key=lambda x:(x["type"]!="dir",x["name"].lower()))


def list_server_files():
    """Return the selected server's top-level entries for the legacy API route."""
    return list_server_entries("")
