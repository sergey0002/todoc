# Changelog

All notable changes of `skill-manager` are recorded here. Versions follow
[Semantic Versioning](https://semver.org/); release tags are
`skill-manager-vX.Y.Z` while the package lives inside its host repository.

## [Unreleased] — 0.1.0.dev0

### Added

- Package skeleton: `SkillError` with stable codes and exit codes by kind,
  data model `SkillInfo` / `SectionMeta`, ports `FrontMatterParser` and
  `IgnorePredicate`.
- Vault scanner `scan_vault` and duplicate check `check_duplicates`, word for
  word compatible with the host scanner when run with `parse_yaml_lite`.
  Strict mode (`strict=True`) adds `skills.long_compatibility`,
  `skills.bad_metadata`, `skills.bad_allowed_tools`, `skills.long_body` and
  `skills.missing_reference` (the last two are warnings).
- Front matter parsers: `parse_yaml_lite` (host semantics) and the default
  `parse_front_matter` with block scalars, lists and one-level maps.
- The scanner always skips `.skill-manager/` service directories.
- Tree and router: `match_skills` (slice: `within`, mute, `query` over names,
  descriptions, paths and section title, description, aliases and tags),
  `filter_skills` (slice limited by depth), `vault_counts`, `skills_fold` /
  `fold_sections` (cascading counts, folded sections on the depth boundary),
  `router` (direct children of a node, descriptions only) and
  `render_tree_text`, which matches the host text tree byte for byte.
- `load_section_meta`: lenient reader of section `.config.json` files.
- Standalone CLI `skill-manager` with stub commands `tree`, `router`, `read`,
  `install`, `check`, `attach`, `place`, `index`, `validate`.
- Local gates and `tools/check_isolated.py`, which installs a copy of the
  package into a fresh virtual environment outside the repository.
