# Tasks

## Test map

| Requirement | Scenario | Test file or evidence | Check | State |
|---|---|---|---|---|
| First-party packs | The shipped packs pass pack-check | `evals/packs/test_shipped_packs.py` | `test_shipped_packs_pass_pack_check` | green |
| First-party packs | gamedev without its shared pack | `evals/update/test_shipped_packs.py` | `test_gamedev_without_ui_prototyping_refused` | green |
| First-party packs | godot on its own | `evals/update/test_shipped_packs.py` | `test_godot_alone` | green |
| Listed skills | Skills installed with their packs | `evals/update/test_shipped_packs.py` | `test_all_shipped_packs_install_only_their_skills` | green |
| Listed skills | A description too long | `evals/packs/test_shipped_packs.py` | `test_description_cap` | green |
| Third-party notices | Clean skill trees | `evals/packs/test_shipped_packs.py` | `test_no_third_party_markers` with the expanded shipped inventory | green |
| Third-party notices | A leftover credit | `evals/packs/test_shipped_packs.py` | `test_leftover_credit_fails` | green |
| Standalone install and rules | Standalone installation | `evals/update/test_shipped_packs.py` | `test_unreal_alone` | green |
| Standalone install and rules | Rules reach their artifacts | `evals/packs/test_shipped_packs.py` | `test_unreal_rules_reach_only_their_artifacts` | green |
| Standalone install and rules | Evidence rule retains its task marker and destination | `evals/packs/test_shipped_packs.py` | `test_unreal_rules_reach_only_their_artifacts` | green |
| Standalone install and rules | An evidence task does not depend on a particular tool | `evidence/pack-source-check.md` | Optional tools | n/a (D4 source walkthrough; no project tool run) |
| Root and nested signal | Both project locations and glob readings | `evals/update/test_shipped_packs.py` | `test_unreal_project_signals` | green |
| Root and nested signal | Similar filename is not a project | `evals/update/test_shipped_packs.py` | `test_unreal_project_signals` | green |
| Engine association | Version and build associations | `evidence/pack-source-check.md` | Association and docs | n/a (D4 synthetic-fixture walkthrough; no installed engine) |
| Engine association | Documentation version comes from the build | `evals/packs/test_shipped_packs.py` | `test_unreal_command_and_docs_templates` | green |
| Engine association | A project change crosses an engine boundary | `evidence/pack-source-check.md` | Files and systems | n/a (D4 source walkthrough; no content edit) |
| In-engine checks | Command examples select the appropriate execution path | `evals/packs/test_shipped_packs.py` | `test_unreal_command_and_docs_templates` | green |
| In-engine checks | Broken examples are refused by the pack eval | `evals/packs/test_shipped_packs.py` | `test_unreal_template_errors_name_the_route` | green |
| In-engine checks | Command arguments cross a parser boundary | `evidence/pack-source-check.md` | Launch boundary | n/a (D4 source walkthrough; no shell or engine launch) |
| In-engine checks | Results are incomplete or missing | `evidence/pack-source-check.md` | Incomplete evidence | n/a (D4 source walkthrough; no engine run) |
| In-engine checks | A reproducible run reaches a requested state | `evidence/pack-source-check.md` | Scripted input and debug dumps | n/a (D4 source walkthrough; no engine run) |
| Multiplayer design | The shared reference is reachable and engine-neutral | `evals/packs/test_shipped_packs.py` | `test_multiplayer_reference_route`, `test_engine_neutral_lines_and_files` | green |
| Multiplayer design | Related topics keep separate owners | `evidence/pack-source-check.md` | Routing walkthrough | n/a (D4 route walkthrough; no prose assertion) |
| Engine and path isolation | Engine identifiers in other packs are refused | `evals/packs/test_shipped_packs.py` | `test_unreal_identifiers_do_not_leak` | green |
| Engine and path isolation | Bundled guidance uses portable paths | `evals/packs/test_shipped_packs.py` | `test_unreal_guidance_uses_portable_paths` | green |
| Engine and path isolation | A local absolute path is rejected | `evals/packs/test_shipped_packs.py` | `test_unreal_guidance_uses_portable_paths` | green |

## 1. Ship the standalone pack and shared multiplayer reference

- [x] 1.1 Extend the shipped-pack evals and add the synthetic descriptor cases first. Observe a red result in each of the two test modules for the missing pack or its content. Use shipped files and fixtures only; check machine contracts, not prose.
- [x] 1.2 Add the standalone manifest and engine skill, route the neutral multiplayer reference and remove duplicate guidance, and update the pack guide. Implement C1–C7 and verify both shipped-pack modules and `sw update pack-check --download . --pack unreal`. Flip the automated rows green only after their checks run.
- [x] 1.3 [evidence] Check original wording and examples against the public source brief. Walk through the task rule, association and missing-doc cases, file and system boundaries, incomplete evidence, scripted input and debug dumps, and the topic split. Record the results, not a live engine claim → evidence/pack-source-check.md

## Workflow follow-up

- Run the suite-map test after new files are tracked. Run the pre-ship review with Claude and open the PR once its gate passes.
- Archive on the PR branch after code CI and reviewers settle; the owner merges. The real-project run is deferred until the pack ships.
