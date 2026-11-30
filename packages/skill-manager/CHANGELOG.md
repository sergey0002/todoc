# Changelog

All notable changes of `skill-manager` are recorded here. Versions follow
[Semantic Versioning](https://semver.org/); release tags are
`skill-manager-vX.Y.Z` while the package lives inside its host repository.

## [Unreleased] — 0.1.0.dev0

### Added

- Package skeleton: `SkillError` with stable codes and exit codes by kind,
  data model `SkillInfo` / `SectionMeta`, ports `FrontMatterParser` and
  `IgnorePredicate`.
- Standalone CLI `skill-manager` with stub commands `tree`, `router`, `read`,
  `install`, `check`, `attach`, `place`, `index`, `validate`.
- Local gates and `tools/check_isolated.py`, which installs a copy of the
  package into a fresh virtual environment outside the repository.
