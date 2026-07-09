from pathlib import Path
import mimetypes
import shutil

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("files")

# Root directory the server is allowed to access
ROOT = Path.cwd() / "ai_data"
ROOT = ROOT.resolve()


def safe_path(path: str) -> Path:
    """
    Prevent path traversal outside ROOT.
    """
    target = (ROOT / path).resolve()

    if target != ROOT and ROOT not in target.parents:
        raise ValueError("Access outside root directory is not allowed.")

    return target


# ---------------------------------------------------------------------
# Directory operations
# ---------------------------------------------------------------------

@mcp.tool()
def pwd() -> str:
    """Return the current root directory."""
    return str(ROOT)


@mcp.tool()
def list_files(path: str = ".", recursive: bool = True) -> list[str]:
    """
    List files and directories.
    """
    base = safe_path(path)

    if not base.exists():
        raise FileNotFoundError(path)

    if recursive:
        return [
            str(p.relative_to(ROOT))
            for p in sorted(base.rglob("*"))
        ]

    return [
        str(p.relative_to(ROOT))
        for p in sorted(base.iterdir())
    ]


@mcp.tool()
def tree(path: str = ".") -> list[str]:
    """Return directory tree."""
    base = safe_path(path)

    return [
        str(p.relative_to(ROOT))
        for p in sorted(base.rglob("*"))
    ]


# ---------------------------------------------------------------------
# Read operations
# ---------------------------------------------------------------------

@mcp.tool()
def read_file(path: str) -> str:
    """
    Read a text file.
    """
    file = safe_path(path)

    if not file.exists():
        raise FileNotFoundError(path)

    return file.read_text(encoding="utf-8")


@mcp.tool()
def read_files(paths: list[str]) -> dict[str, str]:
    """
    Read multiple files.
    """
    output = {}

    for p in paths:
        output[p] = read_file(p)

    return output


@mcp.tool()
def file_info(path: str) -> dict:
    """
    Get metadata for a file.
    """
    file = safe_path(path)

    stat = file.stat()

    return {
        "name": file.name,
        "path": str(file.relative_to(ROOT)),
        "is_file": file.is_file(),
        "is_dir": file.is_dir(),
        "size": stat.st_size,
        "mime": mimetypes.guess_type(file.name)[0],
    }


# ---------------------------------------------------------------------
# Write operations
# ---------------------------------------------------------------------

@mcp.tool()
def create_file(path: str, content: str = "") -> str:
    """
    Create a new file.
    """
    file = safe_path(path)

    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(content, encoding="utf-8")

    return f"Created {file.relative_to(ROOT)}"


@mcp.tool()
def write_file(path: str, content: str) -> str:
    """
    Overwrite file contents.
    """
    file = safe_path(path)

    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(content, encoding="utf-8")

    return f"Wrote {len(content)} bytes"


@mcp.tool()
def append_file(path: str, content: str) -> str:
    """
    Append to a file.
    """
    file = safe_path(path)

    file.parent.mkdir(parents=True, exist_ok=True)

    with file.open("a", encoding="utf-8") as f:
        f.write(content)

    return "Appended successfully"


# ---------------------------------------------------------------------
# Delete operations
# ---------------------------------------------------------------------

@mcp.tool()
def delete_file(path: str) -> str:
    """
    Delete a file.
    """
    file = safe_path(path)

    if file.is_dir():
        raise ValueError("Path is a directory.")

    file.unlink()

    return "Deleted"


@mcp.tool()
def delete_directory(path: str) -> str:
    """
    Delete a directory recursively.
    """
    directory = safe_path(path)

    shutil.rmtree(directory)

    return "Directory deleted"


# ---------------------------------------------------------------------
# Directory creation
# ---------------------------------------------------------------------

@mcp.tool()
def create_directory(path: str) -> str:
    """
    Create directory.
    """
    directory = safe_path(path)

    directory.mkdir(parents=True, exist_ok=True)

    return "Directory created"


# ---------------------------------------------------------------------
# Rename / Move
# ---------------------------------------------------------------------

@mcp.tool()
def rename(old_path: str, new_path: str) -> str:
    """
    Rename or move a file.
    """
    old = safe_path(old_path)
    new = safe_path(new_path)

    new.parent.mkdir(parents=True, exist_ok=True)
    old.rename(new)

    return "Renamed"


@mcp.tool()
def copy(src: str, dst: str) -> str:
    """
    Copy a file.
    """
    s = safe_path(src)
    d = safe_path(dst)

    d.parent.mkdir(parents=True, exist_ok=True)

    shutil.copy2(s, d)

    return "Copied"


# ---------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------

@mcp.tool()
def search_files(name: str) -> list[str]:
    """
    Search files by filename.
    """
    return [
        str(p.relative_to(ROOT))
        for p in ROOT.rglob(f"*{name}*")
    ]


@mcp.tool()
def grep(text: str, path: str = ".") -> dict[str, list[int]]:
    """
    Search text inside files.
    Returns line numbers containing the text.
    """
    base = safe_path(path)

    matches = {}

    for file in base.rglob("*"):
        if not file.is_file():
            continue

        try:
            lines = file.read_text(
                encoding="utf-8",
                errors="ignore",
            ).splitlines()

            hits = [
                i + 1
                for i, line in enumerate(lines)
                if text in line
            ]

            if hits:
                matches[str(file.relative_to(ROOT))] = hits

        except Exception:
            pass

    return matches


# ---------------------------------------------------------------------

if __name__ == "__main__":
    mcp.run()
