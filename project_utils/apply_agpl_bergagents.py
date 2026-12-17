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


def replace_berg_header(content: str, header: str) -> str | None:
    """Rewrite a file's existing berg AGPL header block in place.

    A file matches only when its opening lines are the berg header shape: a
    run of '#' comment lines starting on line 1 that contains the AGPL
    notice and ends with the AGPL URL line. Only that run is replaced;
    everything after it is kept verbatim, which makes the operation
    idempotent.

    :param content:  Full current file text.
    :param header:  Freshly rendered '#'-style header to write in its place.
    :return:  New file text when the file matched, otherwise None.
    """
    lines = content.split("\n")

    # Line 1 must be a plain '#' comment: no shebang above a header, no
    # leading blank line, no file that opens with a docstring instead.
    if not lines or not lines[0].startswith("#") or lines[0].startswith("#!"):
        return None

    end = 0
    while end < len(lines) and lines[end].startswith("#"):
        end += 1

    run = lines[:end]
    if "GNU Affero General Public License" not in "\n".join(run):
        return None
    if AGPL_URL_MARKER not in run[-1]:
        return None

    # Render the header without its trailing blank line: the blank line that
    # separated the old header run from the body is preserved from the file.
    return header.rstrip("\n") + "\n" + "\n".join(lines[end:])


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
                elif header.startswith("#"):
                    # '#'-style headers carry the berg block as a leading
                    # comment run; other comment styles stay add-only.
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
