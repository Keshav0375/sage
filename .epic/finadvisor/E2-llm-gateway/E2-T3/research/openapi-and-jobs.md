# E2-T3 openapi and jobs

## (A) GitHub OpenAPI: branch protection PUT request schema
answer: The spec info.version is 1.1.4. The PUT /repos/{owner}/{repo}/branches/{branch}/protection requestBody schema is below, verbatim.
evidence: https://raw.githubusercontent.com/github/rest-api-description/main/descriptions/api.github.com/api.github.com.json "info.version": "1.1.4" (fetched this run)

```json
{
 "type": "object",
 "properties": {
  "required_status_checks": {
   "type": "object",
   "description": "Require status checks to pass before merging. Set to `null` to disable.",
   "nullable": true,
   "properties": {
    "strict": {
     "type": "boolean",
     "description": "Require branches to be up to date before merging."
    },
    "contexts": {
     "type": "array",
     "deprecated": true,
     "description": "**Closing down notice**: The list of status checks to require in order to merge into this branch. If any of these checks have recently been set by a particular GitHub App, they will be required to come from that app in future for the branch to merge. Use `checks` instead of `contexts` for more fine-grained control.",
     "items": {
      "type": "string"
     }
    },
    "checks": {
     "type": "array",
     "description": "The list of status checks to require in order to merge into this branch.",
     "items": {
      "type": "object",
      "required": [
       "context"
      ],
      "properties": {
       "context": {
        "type": "string",
        "description": "The name of the required check"
       },
       "app_id": {
        "type": "integer",
        "description": "The ID of the GitHub App that must provide this check. Omit this field to automatically select the GitHub App that has recently provided this check, or any app if it was not set by a GitHub App. Pass -1 to explicitly allow any app to set the status."
       }
      }
     }
    }
   },
   "required": [
    "strict",
    "contexts"
   ]
  },
  "enforce_admins": {
   "type": "boolean",
   "description": "Enforce all configured restrictions for administrators. Set to `true` to enforce required status checks for repository administrators. Set to `null` to disable.",
   "nullable": true
  },
  "required_pull_request_reviews": {
   "type": "object",
   "description": "Require at least one approving review on a pull request, before merging. Set to `null` to disable.",
   "nullable": true,
   "properties": {
    "dismissal_restrictions": {
     "type": "object",
     "description": "Specify which users, teams, and apps can dismiss pull request reviews. Pass an empty `dismissal_restrictions` object to disable. User and team `dismissal_restrictions` are only available for organization-owned repositories. Omit this parameter for personal repositories.",
     "properties": {
      "users": {
       "type": "array",
       "description": "The list of user `login`s with dismissal access",
       "items": {
        "type": "string"
       }
      },
      "teams": {
       "type": "array",
       "description": "The list of team `slug`s with dismissal access",
       "items": {
        "type": "string"
       }
      },
      "apps": {
       "type": "array",
       "description": "The list of app `slug`s with dismissal access",
       "items": {
        "type": "string"
       }
      }
     }
    },
    "dismiss_stale_reviews": {
     "type": "boolean",
     "description": "Set to `true` if you want to automatically dismiss approving reviews when someone pushes a new commit."
    },
    "require_code_owner_reviews": {
     "type": "boolean",
     "description": "Blocks merging pull requests until [code owners](https://docs.github.com/articles/about-code-owners/) review them."
    },
    "required_approving_review_count": {
     "type": "integer",
     "description": "Specify the number of reviewers required to approve pull requests. Use a number between 1 and 6 or 0 to not require reviewers."
    },
    "require_last_push_approval": {
     "type": "boolean",
     "description": "Whether the most recent push must be approved by someone other than the person who pushed it. Default: `false`.",
     "default": false
    },
    "bypass_pull_request_allowances": {
     "type": "object",
     "description": "Allow specific users, teams, or apps to bypass pull request requirements.",
     "properties": {
      "users": {
       "type": "array",
       "description": "The list of user `login`s allowed to bypass pull request requirements.",
       "items": {
        "type": "string"
       }
      },
      "teams": {
       "type": "array",
       "description": "The list of team `slug`s allowed to bypass pull request requirements.",
       "items": {
        "type": "string"
       }
      },
      "apps": {
       "type": "array",
       "description": "The list of app `slug`s allowed to bypass pull request requirements.",
       "items": {
        "type": "string"
       }
      }
     }
    }
   }
  },
  "restrictions": {
   "type": "object",
   "description": "Restrict who can push to the protected branch. User, app, and team `restrictions` are only available for organization-owned repositories. Set to `null` to disable.",
   "nullable": true,
   "properties": {
    "users": {
     "type": "array",
     "description": "The list of user `login`s with push access",
     "items": {
      "type": "string"
     }
    },
    "teams": {
     "type": "array",
     "description": "The list of team `slug`s with push access",
     "items": {
      "type": "string"
     }
    },
    "apps": {
     "type": "array",
     "description": "The list of app `slug`s with push access",
     "items": {
      "type": "string"
     }
    }
   },
   "required": [
    "users",
    "teams"
   ]
  },
  "required_linear_history": {
   "type": "boolean",
   "description": "Enforces a linear commit Git history, which prevents anyone from pushing merge commits to a branch. Set to `true` to enforce a linear commit history. Set to `false` to disable a linear commit Git history. Your repository must allow squash merging or rebase merging before you can enable a linear commit history. Default: `false`. For more information, see \"[Requiring a linear commit history](https://docs.github.com/github/administering-a-repository/requiring-a-linear-commit-history)\" in the GitHub Help documentation."
  },
  "allow_force_pushes": {
   "type": "boolean",
   "description": "Permits force pushes to the protected branch by anyone with write access to the repository. Set to `true` to allow force pushes. Set to `false` or `null` to block force pushes. Default: `false`. For more information, see \"[Enabling force pushes to a protected branch](https://docs.github.com/github/administering-a-repository/enabling-force-pushes-to-a-protected-branch)\" in the GitHub Help documentation.\"",
   "nullable": true
  },
  "allow_deletions": {
   "type": "boolean",
   "description": "Allows deletion of the protected branch by anyone with write access to the repository. Set to `false` to prevent deletion of the protected branch. Default: `false`. For more information, see \"[Enabling force pushes to a protected branch](https://docs.github.com/github/administering-a-repository/enabling-force-pushes-to-a-protected-branch)\" in the GitHub Help documentation."
  },
  "block_creations": {
   "type": "boolean",
   "description": "If set to `true`, the `restrictions` branch protection settings which limits who can push will also block pushes which create new branches, unless the push is initiated by a user, team, or app which has the ability to push. Set to `true` to restrict new branch creation. Default: `false`."
  },
  "required_conversation_resolution": {
   "type": "boolean",
   "description": "Requires all conversations on code to be resolved before a pull request can be merged into a branch that matches this rule. Set to `false` to disable. Default: `false`."
  },
  "lock_branch": {
   "type": "boolean",
   "description": "Whether to set the branch as read-only. If this is true, users will not be able to push to the branch. Default: `false`.",
   "default": false
  },
  "allow_fork_syncing": {
   "type": "boolean",
   "description": "Whether users can pull changes from upstream when the branch is locked. Set to `true` to allow fork syncing. Set to `false` to prevent fork syncing. Default: `false`.",
   "default": false
  }
 },
 "required": [
  "required_status_checks",
  "enforce_admins",
  "required_pull_request_reviews",
  "restrictions"
 ]
}
```

## (B) Workflows on origin/master
answer: ci.yml has 7 jobs and pr-ticket.yml has 1 job; none of the jobs has a job-level name:. Workflow-level names are CI (ci.yml:1) and pr-ticket (pr-ticket.yml:1).
evidence: git show origin/master:.github/workflows/ci.yml:3-7 "on:" block: pull_request branches [main, master]; push branches [main, master]
evidence: git show origin/master:.github/workflows/pr-ticket.yml:6-9 "on:" block: pull_request branches [master], types [opened, reopened, edited, synchronize, ready_for_review]

| File | Job id | Line | Job-level name: |
|---|---|---|---|
| ci.yml | backend-static | 32 | no name: |
| ci.yml | backend-unit | 97 | no name: |
| ci.yml | backend-integration | 128 | no name: |
| ci.yml | compose | 240 | no name: |
| ci.yml | pip-audit | 272 | no name: |
| ci.yml | gitleaks | 304 | no name: |
| ci.yml | trivy | 325 | no name: |
| pr-ticket.yml | ticket-title | 16 | no name: |

## Not found
Job-level name: was searched for in both files (git show origin/master, read only). Nothing was fetched, checked out or changed. No gh commands and no GitHub setting changes were run.
