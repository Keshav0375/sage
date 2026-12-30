# E2-T4 actions/download-artifact research
## Which tag is the current stable release?
answer: The latest non-prerelease release is v8.0.2 (GitHub "Latest" badge). Its commit is 9000827ccba6bdab643e8b6fd33ac0654aef8333, a lightweight tag (no ^{} line). The major tag v8 points to the same SHA, so v8 carries v8.0.2.
evidence: `git ls-remote --tags https://github.com/actions/download-artifact` → `9000827ccba6bdab643e8b6fd33ac0654aef8333	refs/tags/v8.0.2`
evidence: `9000827ccba6bdab643e8b6fd33ac0654aef8333	refs/tags/v8`
evidence: https://github.com/actions/download-artifact/releases/latest (fetched) "[Latest](/actions/download-artifact/releases/latest)" shown under the heading "v8.0.2"; SHA shown in short form 9000827
## Full ls-remote lines for the SHA
9000827ccba6bdab643e8b6fd33ac0654aef8333	refs/tags/v8.0.2
9000827ccba6bdab643e8b6fd33ac0654aef8333	refs/tags/v8
## README at v8.0.2 (fetched via WebFetch from raw.githubusercontent.com/actions/download-artifact/v8.0.2/README.md)
Caveat: these quotes come from a small model summary of the page, not a raw byte copy. Verify exact wording before using them in code or ADRs.
- pattern: "A glob pattern to the artifacts that should be downloaded." and "Ignored if name is specified."
- merge-multiple: "When multiple artifacts are matched, this changes the behavior of the destination directories." Default: "Optional. Default is 'false'".
- name: "Name of the artifact to download." and "If unspecified, all artifacts for the run are downloaded."
- path: "Destination path. Supports basic tilde expansion." Default: "Optional. Default is $GITHUB_WORKSPACE". Relative path resolution: not stated.
- layout without merge-multiple: "a directory denoted by the artifacts name will be created for each individual artifact."
- layout with merge-multiple: README shows `path/to/artifacts/` with the contents directly, introduced by "Which will result in:".
- upload-artifact compatibility: only "only supports files uploaded with `actions/upload-artifact@v7` and `archive: false` set" and a reference to "`actions/upload-artifact@v4+`" for immutable artifacts. Statements for v4/v5/v6 specifically: not stated.
- hidden files: not stated.
- re-run behaviour: not stated.
- runner / Node version: only GHES note: "is not currently supported on GitHub Enterprise Server (GHES) yet." and GHES use of v3 (Node 16) or v3-node20. Runner requirements: not stated.
## Not found
- Relative path rule, hidden files, re-run behaviour, runner requirements: searched the v8.0.2 README via WebFetch only. Not checked: the action.yml at the tag, the releases page notes, or the repo's docs folder.
