// The libc functions sw needs on Linux and macOS (D12, D8): bound by hand over
// package:ffi. The process's own symbols are used, so no library path differs
// between the two systems. Opened on first use.
import 'dart:ffi';
import 'dart:io' show Platform;

import 'package:ffi/ffi.dart';

final DynamicLibrary _libc = DynamicLibrary.process();

final int Function() _setsid = _libc
    .lookupFunction<Int32 Function(), int Function()>('setsid');

final int Function(int, int) _kill = _libc
    .lookupFunction<Int32 Function(Int32, Int32), int Function(int, int)>(
      'kill',
    );

final int Function(int) _sysconf = _libc
    .lookupFunction<Long Function(Int32), int Function(int)>('sysconf');

// open(2) is variadic: the mode goes through VarArgs so it is passed right on every ABI.
final int Function(Pointer<Uint8>, int, int) _open = _libc
    .lookupFunction<
      Int32 Function(Pointer<Uint8>, Int32, VarArgs<(Int32,)>),
      int Function(Pointer<Uint8>, int, int)
    >('open');

final int Function(int, Pointer<Uint8>, int, int) _faccessat = _libc
    .lookupFunction<
      Int32 Function(Int32, Pointer<Uint8>, Int32, Int32),
      int Function(int, Pointer<Uint8>, int, int)
    >('faccessat');

final int Function(int) _close = _libc
    .lookupFunction<Int32 Function(Int32), int Function(int)>('close');

final _statx = _libc.providesSymbol('statx')
    ? _libc.lookupFunction<
        Int32 Function(Int32, Pointer<Utf8>, Int32, Uint32, Pointer<Uint8>),
        int Function(int, Pointer<Utf8>, int, int, Pointer<Uint8>)
      >('statx')
    : null;
final _errnoLocation = _libc
    .lookupFunction<Pointer<Int32> Function(), Pointer<Int32> Function()>(
      '__errno_location',
    );

/// Whether two Linux paths resolve to the same inode, following links.
/// False also means the second path disappeared; null means indeterminate.
/// Call only on Linux; statx(2) is not available on macOS.
bool? sameLinuxInode(String first, String second) {
  final statx = _statx;
  if (statx == null) return null;
  // Linux's fixed 256-byte statx ABI: mask at 0x00, inode at 0x20, and
  // filesystem device major/minor at 0x88/0x8c (linux/stat.h).
  const wantInode = 0x100;
  final data = calloc<Uint8>(256);
  bool? stat(String path) {
    final name = path.toNativeUtf8();
    try {
      if (statx(atFdcwd, name, 0, wantInode, data) != 0) {
        final errno = _errnoLocation().value;
        return errno == 2 || errno == 20 ? false : null; // ENOENT, ENOTDIR
      }
      return (data.cast<Uint32>().value & wantInode) != 0 ? true : null;
    } finally {
      malloc.free(name);
    }
  }

  try {
    if (stat(first) != true) return null;
    final inode = (data + 0x20).cast<Uint64>();
    final device = (data + 0x88).cast<Uint32>();
    final (ino, major, minor) = (inode.value, device[0], device[1]);
    final found = stat(second);
    if (found != true) return found;
    return inode.value == ino && device[0] == major && device[1] == minor;
  } finally {
    calloc.free(data);
  }
}

const int sigkill = 9;

/// Creates the file at [path] (NUL-free bytes) with `O_CREAT|O_EXCL|O_WRONLY` and [mode], then closes it.
/// False when it fails, including when the path already exists.
bool createExclusive(List<int> path, int mode) {
  // O_WRONLY is 1; O_CREAT and O_EXCL are 0x40 and 0x80 on Linux, 0x200 and 0x800 on macOS.
  final flags = Platform.isMacOS ? 0x1 | 0x200 | 0x800 : 0x1 | 0x40 | 0x80;
  final pointer = calloc<Uint8>(path.length + 1);
  try {
    pointer.asTypedList(path.length).setAll(0, path);
    final fd = _open(pointer, flags, mode);
    if (fd < 0) return false;
    _close(fd);
    return true;
  } finally {
    calloc.free(pointer);
  }
}

/// Makes the calling process the leader of a new session and process group.
/// False when it fails (for example, it already leads a group).
bool setsid() => _setsid() != -1;

/// `kill(2)`; true when the signal was sent. A negative [pid] signals the
/// process group with that ID.
bool kill(int pid, int signal) => _kill(pid, signal) == 0;

/// `sysconf(_SC_ARG_MAX)`: the byte limit of a command line and its
/// environment (`getconf ARG_MAX`), or null when the system does not say.
int? argMax() {
  // _SC_ARG_MAX is 0 on Linux and 1 on macOS.
  final value = _sysconf(Platform.isMacOS ? 1 : 0);
  return value > 0 ? value : null;
}

/// `AT_FDCWD` for [macos] or Linux: -2 or -100.
int atFdcwdFor({required bool macos}) => macos ? -2 : -100;

/// `AT_EACCESS` for [macos] or Linux: 0x10 or 0x200.
int atEaccessFor({required bool macos}) => macos ? 0x10 : 0x200;

/// `AT_FDCWD` of the running OS.
int get atFdcwd => atFdcwdFor(macos: Platform.isMacOS);

/// `AT_EACCESS` of the running OS.
int get atEaccess => atEaccessFor(macos: Platform.isMacOS);

/// True when the process can execute [path] (NUL-free bytes) by its effective
/// user and group IDs: `faccessat(AT_FDCWD, path, X_OK, AT_EACCESS) == 0`.
bool canExecuteEffective(List<int> path) {
  const xOk = 1;
  final pointer = calloc<Uint8>(path.length + 1);
  try {
    pointer.asTypedList(path.length).setAll(0, path);
    return _faccessat(atFdcwd, pointer, xOk, atEaccess) == 0;
  } finally {
    calloc.free(pointer);
  }
}
