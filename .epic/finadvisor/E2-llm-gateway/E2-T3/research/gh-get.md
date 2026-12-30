# E2-T3 gh GET output (2026-12-30)
Commands: four read-only GET calls, run one at a time. No settings changed.

## gh api repos/Keshav0375/FinAdvisor/branches/master/protection
exit: 0
stdout: {"url":"https://api.github.com/repos/Keshav0375/FinAdvisor/branches/master/protection","required_status_checks":{"url":"https://api.github.com/repos/Keshav0375/FinAdvisor/branches/master/protection/required_status_checks","strict":false,"contexts":["compose","ticket-title","backend-static","backend-unit","backend-integration","pip-audit","gitleaks","trivy"],"contexts_url":"https://api.github.com/repos/Keshav0375/FinAdvisor/branches/master/protection/required_status_checks/contexts","checks":[{"context":"compose","app_id":15368},{"context":"ticket-title","app_id":null},{"context":"backend-static","app_id":15368},{"context":"backend-unit","app_id":15368},{"context":"backend-integration","app_id":15368},{"context":"pip-audit","app_id":15368},{"context":"gitleaks","app_id":15368},{"context":"trivy","app_id":15368}]},"required_signatures":{"url":"https://api.github.com/repos/Keshav0375/FinAdvisor/branches/master/protection/required_signatures","enabled":false},"enforce_admins":{"url":"https://api.github.com/repos/Keshav0375/FinAdvisor/branches/master/protection/enforce_admins","enabled":false},"required_linear_history":{"enabled":false},"allow_force_pushes":{"enabled":false},"allow_deletions":{"enabled":false},"block_creations":{"enabled":false},"required_conversation_resolution":{"enabled":false},"lock_branch":{"enabled":false},"allow_fork_syncing":{"enabled":false}}
stderr: (none)

## gh api repos/Keshav0375/FinAdvisor/branches/main/protection
exit: 1
stdout: {"message":"Branch not protected","documentation_url":"https://docs.github.com/rest/branches/branch-protection#get-branch-protection","status":"404"}
stderr: gh: Branch not protected (HTTP 404)

## gh api repos/Keshav0375/FinAdvisor/rulesets
exit: 0
stdout: []
stderr: (none)

## gh api repos/Keshav0375/FinAdvisor --jq '{private,delete_branch_on_merge,allow_auto_merge,default_branch}'
exit: 0
stdout: {"allow_auto_merge":true,"default_branch":"main","delete_branch_on_merge":true,"private":false}
stderr: (none)
