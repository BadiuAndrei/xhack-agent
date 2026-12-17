Use `search_replace` to make targeted changes to files using SEARCH/REPLACE blocks. This tool finds exact text matches and replaces them.

Arguments:
- `file_path`: The path to the file to modify
- `content`: The SEARCH/REPLACE blocks defining the changes

The content format is:

```
<<<<<<< SEARCH
[exact text to find in the file]
=======
[exact text to replace it with]
>>>>>>> REPLACE
```

You can include multiple SEARCH/REPLACE blocks to make multiple changes to the same file:

```
<<<<<<< SEARCH
def old_function():
    return "old value"
=======
def new_function():
    return "new value"
>>>>>>> REPLACE

<<<<<<< SEARCH
import os
=======
import os
import sys
>>>>>>> REPLACE
```

IMPORTANT:

- The SEARCH text must match EXACTLY (including whitespace, indentation, and line endings)
- The SEARCH section MUST NOT be empty or whitespace-only — empty SEARCH blocks are rejected. To create a new file, use the `write_file` tool instead.
- The SEARCH text must appear exactly once in the file - if it appears multiple times, the tool will error
- Use at least 5 equals signs (=====) between SEARCH and REPLACE sections
- The tool will provide detailed error messages showing context if search text is not found
- Each search/replace block is applied in order, so later blocks see the results of earlier ones
- Be careful with escape sequences in string literals - use \n not \\n for newlines in code

**SAFETY GUARANTEES (the tool enforces these — do not work around them):**

- The `file_path` MUST resolve inside the current project workdir. Paths outside the workdir (e.g. system files, the user's home directory, parent directories via `..`) will be rejected with a `PathSafetyError`. Do not try to bypass this with symlinks or absolute paths — symlinks are followed during resolution and still checked.
- Writes are **atomic**: the tool writes to a temporary sibling file and renames into place, so a crash mid-write cannot corrupt the target.
- Concurrent calls against the same file are serialised with an in-process lock shared with `write_file`. You do not need to coordinate ordering yourself, but you should still avoid issuing redundant parallel edits to the same file.
- If a backup is configured and fails, the edit still proceeds and a warning is returned in `warnings` — read it.
