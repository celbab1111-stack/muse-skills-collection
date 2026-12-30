# Run paid microtask platform queues

## Inventory the queue before working it

- Record the balance, the paid, on review and rejected counts, and the available task count and highest pay for each network before the run starts, so the report can show what the run changed.

- Record which profile holds a live login for the platform and for each task network, and where that profile lives, before deciding any task cannot be done. A manual task cancelled because a run did not know another profile was already logged in is a lost paid task, not a blocker.

- Sort the workable queue by pay from highest to lowest inside the networks and task types the user authorized, and work that order instead of taking tasks in the order the page lists them.

- Skip task types the user excluded and any task that needs a deposit, a trade, a purchase or a paid app before it pays, and list each skipped high value task in the report with that reason instead of quietly passing it.

## Work the run to its time box

- Keep working until the run time box ends or no workable task remains, and switch networks when one network hits its hourly limit or a cooldown instead of idling or ending the run early.

- Return to a limited network inside the same run when its limit frees before the time box ends and higher value tasks remain there, after finishing the workable tasks on the other networks first.

- Respect each network rate limit as a hard budget for the run, such as a follows per hour cap or a small batch per run, and stop that network at the budget even when tasks remain, because one cooldown costs more runs than the extra tasks pay.

- Mark a task whose slots ran out as slot exhausted for this run and move to the next task without retrying it in the same run, then let the next run pick up fresh slots and newly listed tasks.

- Park a task type after repeated rejections with the same diagnosed cause, such as likes rejected while the profile setting already shows them public, and report the parked type and its retry condition instead of burning slots on it every run.

## Prove manual tasks genuinely

- Try every logged in profile and proof tool that can produce genuine proof for a manual task before cancelling or skipping it, and name the profiles checked in the run log when none of them can.

- Capture proof that shows the account identity and the completed state the task requires, submit it once, and record a site submit error as a retry for the next run rather than submitting the same proof again in the same run.

- Never submit empty, reused or fabricated proof, and never count a submitted task as earnings until its status reads paid and the balance moves.

- Keep paid, on review and rejected counts separate in every report, because a run that submits many tasks can still earn nothing when reviews turn into rejections.

## Hand over a login QR the user can scan

- Crop a login QR tightly to the code with its quiet zone, enlarge it with nearest neighbour scaling instead of smoothing, and open the exact image with `muse.read` to check it is sharp before sending it. A full page screenshot shrunk into chat is not a scannable QR.

- Decode the cropped image with a local QR reader when one is available, and recapture from the live page when the decode fails instead of sending a code the user cannot scan.

- Send each refreshed QR under a new file name with its expiry stated, refresh it immediately when the user asks, and keep the login page waiting on that same code while the user scans.

- Verify the login landed in the waiting profile after the scan and record that profile as the logged in holder, so later runs use it for proof instead of asking for another scan.

## Report obstacles, completeness and clearing time

- Report what was done with each task pay and status, then every task that could not be done grouped by network with its exact cause, such as slot exhausted, hourly limit with the time it frees, cooldown, a missing account on another service, a blocked site route, or an excluded task type.

- Name the completeness that would fix each obstacle beside it, such as the account to create, the login to complete, the profile setting to change, the tool to repair, or the user action needed, and say which obstacles only need waiting.

- State the remaining available count and highest remaining pay for each network at the end of the run, because the queue refills and a remaining count without its highest pay hides where the value sits.

- Compute the time to clear the remaining workable tasks from the binding rate limits, dividing the remaining count by the hourly cap or the per run batch, and state that new tasks refill the queue so the figure is a floor for the current list rather than a finish date.

- Give each obstacle one owner and one next retry condition, and fix obstacles one at a time with a verified result for each instead of repeating the same blocked attempt every run without a material change.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Compare earnings per run hour across networks from paid totals alone, and propose dropping a network whose paid rate stays near zero after its obstacles are fixed, leaving the decision and any schedule change to the user.

- Keep a short run log with balance, counts by status, highest pay taken, obstacles and their retry conditions, and read it before the next run so parked and slot exhausted work is not retried blindly.
