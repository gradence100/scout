# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2025-06-02

### Added

- Scan directories for annotation markers (TODO, FIXME, HACK, XXX, NOTE, BUG, OPTIMIZE)
- Word-boundary regex matching to avoid false positives (e.g. "Debug" not matching BUG)
- Binary file and common directory skipping (`.git`, `__pycache__`, `node_modules`, etc.)
- Text and JSON output formats
- Context mode: show annotation text after tag (`-c`/`--context`)
- Count mode: aggregate by tag type (`--count`)
- Custom tag filtering (`-t`/`--tags`)
- Exclusion patterns (`-e`/`--exclude`)
- Hidden file control (`--no-skip-hidden`)
- 23 tests covering all features
