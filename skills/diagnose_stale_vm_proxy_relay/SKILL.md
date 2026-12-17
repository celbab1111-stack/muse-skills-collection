# Diagnose a stale VM proxy relay

## Recognize the pattern

- Suspect a stale relay when one domain times out, stays blank, or refuses the connection through the VM proxy while another domain through the same relay still loads.

- Suspect the relay again when an app shell loads but its API or media domain fails, because a relay can refuse some upstream domains while passing others.

- Treat an apparent bot wall, login barrier, or missing reward as unproven until the relay check below has run, since a dead or stale relay can imitate all three.

## Check the relay before the site

- Record the exact failing domain, the error or blank state, the time, and which profile and route the run used before you change anything.

- Load one known working control domain through the same relay and record whether it succeeds, so you can tell a per domain relay failure from a total outage.

- Run `python3 ~/workspace/tools/vm-escape/session_keeper.py check` to see the recorded session and proxy state, then run the same script with `repair` when it reports a proxy problem it can fix safely.

- Restart the local relay through its established restart path when the check shows it dead or stale, and leave unrelated processes and live sessions untouched.

- Retest the exact failing domain in the same profile and route after the restart, before you switch browsers, open a second session, or ask the user to log in again.

## Classify only after the retest

- Call the failure a relay fault when the same domain loads after the restart, and record the domain, symptom, and fix in the run log so the next run checks the relay first.

- Add the failing domain to the recurring job preflight when the same relay fault repeats, so the job restarts the relay before it reports the site as broken.

- Classify the failure as a datacenter IP block, bot challenge, expired session, or genuine site fault only when the domain still fails the same way after a healthy relay retest.

- Route a confirmed block through the existing egress and session guidance found with `muse.skill_search`, and keep one live session per account while you do it.

- Report which of the two outcomes the retest proved, and name the control domain result beside it, instead of reporting only that the site did not load.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Compare the same domain from the device browser when the relay retest stays ambiguous, and use the difference to separate a relay fault from a site fault without opening a second logged in session.

- Keep a short relay fault log with domain, time, symptom, and whether the restart fixed it, and review it before adding another workaround for the same site.
