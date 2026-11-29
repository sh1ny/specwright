# 0046. Linux source builds stage the executable in a copy child

- Status: accepted
- Date: 2026-11-29
- Amends: 0039 (Linux source-build executable copy only)
- Retains: 0027 (one shipped executable) and 0034 (no shell)

## Context

Linux refuses to execute an inode that still has a writable file descriptor. A process forked during an in-process copy can inherit that descriptor even when it is marked close-on-exec. It keeps the descriptor until it execs or exits, so closing the parent's descriptor, flushing the file, or renaming that inode alone cannot prevent `ETXTBSY`.

## Decision

On Linux, `sw update sw-install --build` runs only the executable copy in a dedicated child. The parent launches `/proc/self/exe`, never the prior installed pathname. If it detects an unlinked image before or after the copy, it returns `file_operation_failed` and places nothing. A path ending in ` (deleted)` is ambiguous; compare device and inode before treating it as an unlink. The copy child opens the writer, writes, flushes, closes it, and exits without starting another process. The parent waits for successful child exit before chmod or version checking.

The parent owns the stage, notice, version check, placement, and cleanup. No shell, extra installed tool, retry, or public command is added. Other platforms and tagged downloads keep their existing paths.

## Consequences

A source-build install starts one extra process on Linux. Its private copy can fail without checking or publishing the stage. The existing best-effort sweep still uses age, not process liveness, and the stage remains private until the normal placement steps.

Known limitation: Dart's AOT runtime separately opens a pathname for its appended snapshot. If another install replaces that pathname between resolution and snapshot loading, Linux can start the original executable image but Dart can load the replacement snapshot before the parent detects the unlink. The parent does not start the replacement by pathname or place the staged build after detecting an unlink. This short startup window is tracked in [#272](https://github.com/sh1ny/specwright/issues/272).
