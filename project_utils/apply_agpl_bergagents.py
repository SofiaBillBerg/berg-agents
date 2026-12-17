# Berg Agents is a sophisticated multi-agent system built with a modular, extensible architecture.
# The system follows a harness-based execution model with multiple specialized agents working together.
#
# Copyright (C) 2026 Sofia Billger Bergström <sofia.billger.bergstrom@gmail.com>
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as
# published by the Free Software Foundation, either version 3 of the
# License, or (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://gnu.org/licenses/agpl-3.0.html>.

"""Project utility to apply AGPLv3 license headers to source files in a directory tree."""

import argparse
import os
import pathlib


AGPL_TEXT = (
    "Berg Agents is a sophisticated multi-agent system built with a modular, extensible architecture. \n"
    "The system follows a harness-based execution model with multiple specialized agents working together.\n\n"
    "Copyright (C) 2026 Sofia Billger Bergström <sofia.billger.bergstrom@gmail.com>\n\n"
    "This program is free software: you can redistribute it and/or modify\n"
    "it under the terms of the GNU Affero General Public License as\n"
    "published by the Free Software Foundation, either version 3 of the\n"
    "License, or (at your option) any later version.\n\n"
    "This program is distributed in the hope that it will be useful,\n"
    "but WITHOUT ANY WARRANTY; without even the implied warranty of\n"
    "MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the\n"
    "GNU Affero General Public License for more details.\n\n"
    "You should have received a copy of the GNU Affero General Public License\n"
    "along with this program.  If not, see <https://gnu.org/licenses/agpl-3.0.html>."
)

EXCLUDED_DIRS = {
    "node_modules",
    ".next",
    ".venv",
    "venv",
    ".git",
    "dist",
    "build"}

# Substring that identifies the AGPL URL line every berg header ends on; a
# header run must terminate on it to count as our header shape.
AGPL_URL_MARKER = "gnu.org/licenses/agpl"

# The notice every berg header carries; a header run must contain it.
AGPL_MARKER = "GNU Affero General Public License"


def get_commented_header(extension: str) -> str | None:
    """Get the AGPLv3 header formatted as a comment for the given file extension.

    :param extension:  File extension (e.g., '.py', '.js', '.ts', etc.)
    :return:  String containing the commented AGPLv3 header or None if the extension is not supported.
    """
    if extension in {".ts", ".css", ".js", ".tsx", ".jsx", ".mjs"}:
        lines = [f" * {line}".rstrip() for line in AGPL_TEXT.split("\n")]
        return "/*\n" + "\n".join(lines) + "\n */\n\n"
    elif extension in {".py", ".sh"}:
        lines = [f"# {line}".rstrip() for line in AGPL_TEXT.split("\n")]
        return "\n".join(lines) + "\n\n"
    return None


def _hash_run(lines: list[str], start: int) -> tuple[int, int] | None:
    """Locate the '#' comment run that starts at `start`.

    :param lines:  File split into lines.
    :param start:  Index of the run's first comment line.
    :return:  ``(start, end)`` half-open bounds of the run, or None when
        that line is not a plain '#' comment.
    """
    if lines[start].startswith("#!"):
        return None
    end = start
    while end < len(lines) and lines[end].startswith("#"):
        end += 1
    return start, end


def _block_run(lines: list[str], start: int) -> tuple[int, int] | None:
    """Locate the ``/* ... */`` comment run that opens at `start`.

    :param lines:  File split into lines.
    :param start:  Index of the run's ``/*`` opening line.
    :return:  ``(start, end)`` half-open bounds of the run, or None when no
        closing ``*/`` follows.
    """
    for index in range(start + 1, len(lines)):
        if "*/" in lines[index]:
            return start, index + 1
    return None


def _header_run(lines: list[str], offset: int) -> tuple[int, int] | None:
    """Locate the header comment run, past a shebang and any blank line.

    :param lines:  File split into lines.
    :param offset:  Index the search starts at - 0 normally, 1 for a shell
        file whose shebang owns line 0.
    :return:  ``(start, end)`` half-open bounds of the run, or None when no
        header comment run opens there.
    """
    index = offset
    while index < len(lines) and not lines[index].strip():
        index += 1
    if index >= len(lines):
        return None
    if lines[index].strip() == "/*":
        return _block_run(lines, index)
    return _hash_run(lines, index)


def _header_url_line(run: list[str]) -> str:
    """Return the run's last line of header text.

    A ``*/`` closer - and any blank ``*`` line above it - is scaffolding, so
    the URL that ends every berg header is the last line above them.

    :param run:  The lines of the matched header run.
    :return:  The line the header's AGPL URL ends on.
    """
    for line in reversed(run):
        if line.strip() not in {"", "*", "*/"}:
            return line
    return ""


def replace_berg_header(content: str, header: str) -> str | None:
    """Rewrite a file's existing berg AGPL header block in place.

    Two shapes carry the berg header. A ``/* ... */`` block - TypeScript,
    JavaScript, CSS - whose opening ``/*`` is the file's first line; and a
    run of '#' comment lines - Python, shell - which a shell file's shebang
    may precede. In both, only the run is replaced and everything after it
    is kept verbatim, which makes the operation idempotent.

    A file matches only when its headers own the file's opening lines and
    carry the AGPL notice ending on the AGPL URL line. A file opening with
    anything else - a docstring, code, a differently worded notice - is not
    a match.

    :param content:  Full current file text.
    :param header:  Freshly rendered header to write in the run's place.
    :return:  New file text when the file matched, otherwise None.
    """
    lines = content.split("\n")

    # A shell shebang owns line 0 and is never part of the run replaced:
    # the header run follows it.
    offset = 1 if lines and lines[0].startswith("#!") else 0

    bounds = _header_run(lines, offset)
    if bounds is None:
        return None
    start, end = bounds

    run = lines[start:end]
    if AGPL_MARKER not in "\n".join(run):
        return None
    # Any gnu.org spelling ends a berg header: the canonical marker or the
    # shortened `<https://gnu.org>` variants six webapp files carry. The
    # notice phrase above is what gates the match; the URL only has to be
    # the license's own.
    if "gnu.org" not in _header_url_line(run):
        return None

    # Render the header without its trailing blank line: the blank line that
    # separated the old header run from the body is preserved from the file.
    # Whatever sat above the run - a shebang, the blank line under it - is
    # kept as the file's own prefix, so a script stays a script. The blank
    # lines the matcher skipped are that separator, so one is added only
    # when the prefix does not already end on it.
    prefix = lines[:start]
    if prefix and prefix[-1].strip():
        prefix.append("")
    return "\n".join([*prefix, header.rstrip("\n"), *lines[end:]])


def main() -> None:
    """Main function to traverse the directory tree and apply AGPLv3 headers.

    Files that already carry a berg header get that header block rewritten
    in place; --rewrite-only limits the run to that path, so files that
    never had a header keep none.
    """
    parser = argparse.ArgumentParser(
        description="Apply the berg AGPLv3 license header across a directory tree."
    )
    parser.add_argument(
        "--rewrite-only",
        action="store_true",
        help="Only rewrite headers that already exist; never add a header to a file that has none.",
    )
    args = parser.parse_args()

    processed_count = 0

    for root, dirs, files in os.walk("."):
        # Modify dirs in-place to drop explicit exclusions AND any dot-directories (.*)
        dirs[:] = [
            d for d in dirs if d not in EXCLUDED_DIRS and not d.startswith(".")
        ]

        for file in files:
            ext = pathlib.Path(file).suffix
            header = get_commented_header(ext.lower())

            if not header:
                continue

            file_path = pathlib.Path(root) / file

            try:
                with pathlib.Path(file_path).open(
                    "r", encoding="utf-8", errors="ignore"
                ) as f:
                    content = f.read()

                if (
                    not args.rewrite_only
                    and "GNU Affero General Public License" not in content
                ):
                    with pathlib.Path(file_path).open(
                        "w", encoding="utf-8"
                    ) as f:
                        f.write(header + content)
                    print(f"Added AGPLv3 header to: {file_path}")
                    processed_count += 1
                else:
                    # Both comment styles carry the berg block as a leading
                    # run; replace_berg_header picks the one the file opens
                    # with and returns None when it matches neither.
                    replaced = replace_berg_header(content, header)
                    if replaced is not None and replaced != content:
                        with pathlib.Path(file_path).open(
                            "w", encoding="utf-8"
                        ) as f:
                            f.write(replaced)
                        print(f"Replaced AGPLv3 header in: {file_path}")
                        processed_count += 1
            except Exception as e:
                print(f"Error processing {file_path}: {e}")

    print(f"Execution completed. Successfully updated {processed_count} files.")


if __name__ == "__main__":
    main()
