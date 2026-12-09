# Enter a make.fun bounty

## Read the kit rules first

- Download the kit and read its RULES.txt before you state any requirement about GitHub, transcripts, signatures or submission.

- Treat the kit as the authority for its rules and check the competition type, deadline, entry limits and transcript gate thresholds in that file.

- Do not carry a rule from one bounty into another without checking the new kit, because the submission route and checks can differ by competition.

- Compare the kit level on the competition page with the local kit level before you build, and download a fresh kit when the site requires a higher level than the local kit reports.

- Read the Enter section in full and follow the numbered steps in order, including the bundle step and the local check step, before you submit.

## Confirm the account and the route before you build

- Ask the user once for the make.fun handle and for a GitHub account, and record only what the user confirms.

- Run login and read its output, and stop when the printed handle does not match the confirmed handle, then ask the user which handle is correct before you build or submit anything.

- Do not assume the user has a GitHub account, and do not tell the user that GitHub is required until you have checked the kit for a source bundle route.

- Use a source bundle when the user has no confirmed GitHub account, and use a public GitHub repository only when the user confirms one, following the kit step for the chosen route.

- Keep each bounty login in its own credentials home and its own keypair file, so a pending login for one bounty does not overwrite the pending login for another.

- Ask the user to confirm readiness to approve right now before you generate a login code, because a code expires after 15 minutes, and send the link and the code only after that confirmation.

## Start the recording before you build

- Start the recording before any build session writes code, and keep it running through the whole build, because a recording that starts after the build cannot enter the build session.

- Point the recorder at the real Muse app directory with the muse-app-dir flag for /home/hatch/agents when the bounty uses a separate credentials home, because a recorder that follows a per-bounty home looks for sessions in the wrong agents folder and seals with no leaves.

- Check the seal before you submit, and only submit when the seal shows no cannot_enter entries and at least one session file, because a seal with no leaves cannot enter the entry.

- Stop the recorder by killing its process and letting it seal itself, and never run record finish while the recorder is still alive, because the site and the local state can seal at different chunks and that seal cannot be recovered.

- Run record finish only when the recorder process is already dead.

## Build, bundle and check

- Start the build in a session that began after the competition opened, and for a source bundle run init in an empty repository first, before you add any entry file.

- Build the entry from the kit starter, revise it in more than one editing pass, and verify it with the checks the kit names, including a play test or screenshots when the competition asks for them.

- Bundle every session that worked on the entry, including subagent sessions, and attach the usage rows the kit requires for Muse app sessions.

- Redact personal details only in the bundle copies, never in the original session files, and never redact code, commands, tool output or reasoning that the checks match against the entry.

- Run the kit local check command on the repository and the transcript bundle, and fix every failed check it prints before you ask for submission approval.

- Re-check the kit level and the seal just before you submit, and refresh the kit and rebuild when either check fails, because a stale kit or an invalid seal wastes a submission attempt.

## Submit only with approval

- Ask for explicit approval before you submit, and name the competition, the handle, the submission route and the deadline in that request.

- Submit with the kit command for the chosen route, sign the entry with the wallet that belongs to the confirmed account, and keep the submission id the status command returns.

- Run the status command after submission, read every check it reports, and tell the user the submission id, the checks that passed and the result date.

- Treat a refused submission as a fixable check failure, read its reason and fix from the status output, and do not submit again until the local check passes.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Websites

- [make.fun](https://make.fun/) for the open bounty list, deadlines and the competition page. Carry the competition id and the deadline into the task and verify them against the downloaded kit.

## Alternatives for better results

- Submit early when the score depends on time, because a tie can go to the earlier receipt and a referral bounty keeps counting signups after submission.

- Build a draft that passes the local check before the login is ready, so the login approval is the only step left when the user confirms readiness.
