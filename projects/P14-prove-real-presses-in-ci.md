# P14 — Prove real presses in CI

`press verify` can pass on a template that `press rebrand` cannot press, or
whose new project fails its own tests. CI must catch both.

**References**

- **Trunk:** [PROJECTS.md](../PROJECTS.md)
- **Predecessor:** [P13](P13-adopt-template-press-rs.md)

### Scope

- Press real copies with several shapes of names, then build and test each new
  project.
- Make `bootstrap-acceptance` safe to use as a required check.

### Out of scope

- Changes to `press` itself, and the sibling entries: P17 in
  `ts-launch-blueprint` and P19 in `rs-launch-blueprint`.

### Name sets

Each runs the full check, in its own CI job:

- `same-shape`: the package name is the repository name with underscores.
- `unrelated`: no name can be derived from another, and none is a dictionary word.
- `one-word`: every name is the same word.

### Tests & Tasks

- [x] [P14-TS01] Press with each name set, then run the full check on the new project.
- [x] [P14-TS02] Test the skip decision, the final result, and that the workflow runs every name set.
- [x] [P14-T01] Run each name set in parallel and report one result that always exists.
- [ ] [P14-T02] Make `bootstrap-acceptance` a required check, once the owner agrees.
- [ ] [P14-T03] Move to template-press 7.1.0 after its release.
