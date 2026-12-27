# Arch fix, group d (diagrams)

| file | change | rendered yes/no | looked at by |
|---|---|---|---|
| 03-3-system-context-and-boundaries-v3-aws | M8: "HTTPS /v1/admin" is "HTTPS /v1" | yes | arch-fix writer, coordinator |
| 14-142-pipeline-overview | order: jobs, migrate, schema-check, kong, api, worker, SPA; rollback covers the services changed in the run | yes | arch-fix writer, coordinator |
| main-05-aws-deployment | demo title on two lines, no line through it; "Private subnets x2"; ECR line to run-task is dashed (themeCSS: mermaid drew a dotted line solid where it hops a line) | yes | arch-fix writer, coordinator |
| main-10-delivery-workflows | same order, smoke check after kong and api; rollback of every service changed in the run | yes | arch-fix writer, coordinator |
| main-12-docker-images-and-rollback | manifest holds digests and SPA version; by hand is a deploy of an older manifest | yes | arch-fix writer, coordinator |
| main-13-everything-as-code | load balancers in core; new jobs/ folder; load balancers removed from app/edge | yes | arch-fix writer, coordinator |
| architecture-diagram.md (section 5 text) | bootstrap apply: first time and after each change (was "one time") | n/a | - |

No image changed for main-11, main-02 to main-04, main-06 to main-09, 04-1, 05-52, big-picture: the grep found no old stack, order, flow or route fact.

Open points: none that contradict the text. Not checked: whether unchanged PNGs also show a dotted line as solid at a line hop.
