import os
import shutil


def move_to_pending_delete(
    paths: list[str], base_folder: str
) -> tuple[list[str], list[str]]:
    """Move files into a _pending_delete/ subfolder inside base_folder.

    Returns (success_list, failure_list). Errors are handled per-file so
    a single failure does not abort the entire batch.
    """
    pending_dir = os.path.join(base_folder, "_pending_delete")
    os.makedirs(pending_dir, exist_ok=True)

    successes: list[str] = []
    failures: list[str] = []

    for path in paths:
        try:
            dest = os.path.join(pending_dir, os.path.basename(path))
            shutil.move(path, dest)
            successes.append(path)
        except Exception:
            failures.append(path)

    return successes, failures
