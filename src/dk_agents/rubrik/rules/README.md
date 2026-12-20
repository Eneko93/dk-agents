# Rubrik rules

Versioned YAML rulesets (`<ruleset>@<version>.yaml`). Every rule needs: `id`, `value` (as a string), `unit`, `valid_from`, `valid_to`, `status` (`draft` | `verified`), `source_url`, `source_quote`, `verified_on`, `verified_by`.

Draft rules block production runs (ADR-0005). The verification checklist (decision D13) is written here in week 2.
