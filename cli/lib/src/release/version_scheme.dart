import 'stop.dart';

/// The project's release versions, independent of the installed sw version.
///
/// Every release comparison uses the configured scheme; it is never inferred
/// from the version string. Capture patterns extract versions, but matching a
/// pattern and sorting the strings cannot implement version precedence.
enum VersionScheme {
  numeric('MAJOR.MINOR.PATCH'),
  semver('Semantic Versioning 2.0.0 (such as 1.4.0-rc.2)'),
  calver('YYYY.MM.PATCH (such as 2031.01.0)');

  const VersionScheme(this.syntax);

  final String syntax;

  OrderedVersion? parse(String version, {bool batchTarget = false}) {
    final match = switch (this) {
      numeric => _numeric.firstMatch(version),
      semver => _semver.firstMatch(version),
      calver => _calver.firstMatch(version),
    };
    if (match == null || match.end != version.length) return null;
    final core = [for (var i = 1; i <= 3; i++) match[i]!];
    if (this == numeric) {
      for (var i = 0; i < core.length; i++) {
        core[i] = int.parse(core[i]).toString();
      }
      if (batchTarget && core.join('.') != version) return null;
    }
    final pre = this == semver ? match[4]?.split('.') : null;
    if (pre != null &&
        pre.any(
          (s) => s.startsWith('0') && s.length > 1 && _digits.hasMatch(s),
        )) {
      return null;
    }
    return OrderedVersion._(core, pre);
  }

  void validateTarget(String version, {required bool batch}) {
    // Per-change numeric status/publish have historically looked up the
    // supplied spelling in history without imposing bump's target grammar.
    if (!batch && this == numeric) return;
    if (parse(version, batchTarget: batch) == null) {
      throw ReleaseStop('bad_target', '$version is not a $syntax version');
    }
  }

  void validateCurrent(String version) {
    if (this != numeric) readCurrent(version);
  }

  /// Opt-in schemes reject a current version outside the chosen syntax.
  /// Numeric callers retain their individual legacy checks.
  OrderedVersion? readCurrent(String version) {
    final value = parse(version);
    if (value == null && this != numeric) {
      throw ReleaseStop(
        'bad_current',
        "the current version '$version' is not $syntax",
      );
    }
    return value;
  }

  /// The highest tagged version in first-appearance order. SemVer build
  /// metadata does not affect precedence, so the later appearance wins ties.
  String? highest(Iterable<String> versions, {OrderedVersion? below}) {
    OrderedVersion? best;
    String? selected;
    for (final version in versions) {
      final value = parse(version);
      if (value == null || (below != null && value.compareTo(below) >= 0)) {
        continue;
      }
      final cmp = best == null ? 1 : value.compareTo(best);
      if (cmp > 0 || (cmp == 0 && this == semver)) {
        best = value;
        selected = version;
      }
    }
    return selected;
  }
}

final _numeric = RegExp(r'^(\d+)\.(\d+)\.(\d+)$');
const _number = r'(0|[1-9][0-9]*)';
const _ids = r'[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*';
final _semver = RegExp(
  '^$_number\\.$_number\\.$_number(?:-($_ids))?(?:\\+$_ids)?\$',
);
final _calver = RegExp(r'^([0-9]{4})\.(0[1-9]|1[0-2])\.' + _number + r'$');
final _digits = RegExp(r'^[0-9]+$');

/// Precedence only. Callers keep the user's original spelling for tags,
/// branch names, paths and version files.
class OrderedVersion implements Comparable<OrderedVersion> {
  OrderedVersion._(this._core, this._pre);

  final List<String> _core;
  final List<String>? _pre;

  @override
  int compareTo(OrderedVersion other) {
    for (var i = 0; i < 3; i++) {
      final cmp = _compareNumber(_core[i], other._core[i]);
      if (cmp != 0) return cmp;
    }
    final a = _pre, b = other._pre;
    if (a == null || b == null) return a == b ? 0 : (a == null ? 1 : -1);
    for (var i = 0; i < a.length && i < b.length; i++) {
      final x = a[i], y = b[i];
      if (x == y) continue;
      final xn = _digits.hasMatch(x), yn = _digits.hasMatch(y);
      if (xn != yn) return xn ? -1 : 1;
      return xn ? _compareNumber(x, y) : x.compareTo(y);
    }
    return a.length.compareTo(b.length);
  }
}

int _compareNumber(String a, String b) =>
    a.length == b.length ? a.compareTo(b) : a.length.compareTo(b.length);
