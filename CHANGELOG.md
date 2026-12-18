# Changelog

Versions follow semantic versioning: MAJOR.MINOR.PATCH. A PATCH release fixes bugs, a MINOR release adds features, and a MAJOR release changes behavior that users rely on.

## [0.1.1] - 2026-12-18
### Added
- Integration, system, and acceptance test suites (32 tests plus 2 known-limitation tests).
- Saved test logs in `logs/`.
- Windows PowerShell run instructions and a test overview in the README.

### Fixed
- B1: The phone-number pattern masked dates and software version numbers (false positives).
- B2: Running the pipeline on a missing file printed a Python traceback.
- B3: Running the pipeline without a file name printed a Python traceback.
- B4: CSV files saved by Excel (with a byte-order mark) had every ticket rejected.

### Known limitations
- L1: Personal names are not masked.
- L2: Organization-specific identifiers such as asset tags are not masked.

## [0.1] - 2026-11-20
### Added
- Ticket loading and validation, privacy masking, reference IDs, grounded prompt builder, and draft checks.
- Ten unit tests.
