# E2-T4 actions/upload-artifact release and README
## Which tag is the current stable release?
answer: The latest non-prerelease release is v7.0.2 (badge "Latest", not Pre-release, published "07 Oct", year not shown). The highest semver tag in ls-remote is also v7.0.2, and v7 is the major tag on the same commit.
evidence: https://github.com/actions/upload-artifact/releases/latest (fetched 2026-12-30) "v7.0.2" with the Latest badge
evidence: git ls-remote --tags https://github.com/actions/upload-artifact (run 2026-12-30) "cf430e030ddbb5b0abf93d22962f4752f3646cd9	refs/tags/v7.0.2"
## What is the full 40-character commit SHA for v7.0.2, and which major tag does it carry?
answer: The SHA is cf430e030ddbb5b0abf93d22962f4752f3646cd9. v7.0.2 is a lightweight tag (no ^{} peeled line), and the major tag v7 points to the same SHA, so v7 carries v7.0.2.
evidence: git ls-remote --tags https://github.com/actions/upload-artifact "cf430e030ddbb5b0abf93d22962f4752f3646cd9	refs/tags/v7"
evidence: git ls-remote --tags https://github.com/actions/upload-artifact "cf430e030ddbb5b0abf93d22962f4752f3646cd9	refs/tags/v7.0.2"
## README at v7.0.2: include-hidden-files
answer: Hidden files are ignored by default. The input default is 'false'.
evidence: https://raw.githubusercontent.com/actions/upload-artifact/v7.0.2/README.md (downloaded and grepped) "By default, hidden files are ignored by this action to avoid unintentionally uploading sensitive information."; "# Optional. Default is 'false'"
evidence: same README "Hidden files are defined as any file beginning with `.` or files within folders beginning with `.`."
## README at v7.0.2: if-no-files-found
answer: Default is warn; the action succeeds and prints a warning. Other values are error and ignore.
evidence: same README "If a path (or paths), result in no files being found for the artifact, the action will succeed but print out a warning."
evidence: same README "if-no-files-found: error # 'warn' or 'ignore' are also available, defaults to `warn`"
## README at v7.0.2: artifact name rules
answer: Names must be unique within the run. The README gives no list of forbidden characters.
evidence: same README "Artifact names must be unique since each created artifact is idempotent so multiple jobs cannot modify the same artifact."
forbidden characters: not stated.
## README at v7.0.2: overwrite
answer: With overwrite true, the existing artifact is replaced and gets a new ID. Default is false.
evidence: same README "Although it's not possible to mutate an Artifact, can completely overwrite one. But do note that this will give the Artifact a new ID, the previous one will no longer exist:"
evidence: WebFetch summary only (not in the grep'd lines): "If true, an artifact with a matching name will be deleted before a new one is uploaded."
## README at v7.0.2: re-running jobs
answer: not stated.
## README at v7.0.2: how relative path is resolved
answer: Relative paths are rooted against the current working directory. The README does not mention GITHUB_WORKSPACE or a working-directory input.
evidence: same README "Relative and absolute file paths are both allowed. Relative paths are rooted against the current working directory."
GITHUB_WORKSPACE / working-directory: not stated.
## README at v7.0.2: runner or Node version requirements
answer: The README states no Node or runner requirement for v7. It only says v4+ is not supported on GHES, and points GHES users to v3.2.2 (Node 24) or v3.2.2-node20 (Node 20).
evidence: same README "`upload-artifact@v4+` is not currently supported on GitHub Enterprise Server (GHES). If you are on GHES, you must use [v3.2.2](...) (Node 24) or [v3.2.2-node20](...) (Node 20)."
## Not found
- Node version for v7 and the runner OS list: not stated in v7.0.2 README (grep for node/runner in /private/tmp/claude-501/s/498598513722/scratchpad/ua-readme.md).
- Forbidden artifact name characters: not stated (grep for forbidden/character found nothing).
- Re-running jobs: not stated (no README match).
- overwrite default-and-delete wording came from a WebFetch summary, not a grep hit; the verbatim grep hit is the "new ID" sentence.
- No repo or GitHub state was changed.
