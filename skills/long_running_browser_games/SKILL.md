# Run long browser game sessions

## Keep one live session

- Open the game in one browser window and one tab only for each account, and keep that tab as the single owner of the account for the whole run.

- Close every other window and tab that holds the same account before you start farming or claiming, and check the browser window list again after any restart.

- Treat a Playing somewhere else message as proof that a second session is live, and stop to find and close it instead of opening another session to compete with it.

- Restart the game only after you confirm the old session is closed or unreachable, and open the replacement only then.

- Work in short chunks and check the result of each click before you make the next one, because a new browser window can retire after only a few minutes without warning.

- When the browser retires in the middle of a click, treat that click as unknown and recheck the game state in the new window instead of assuming the click worked or failed.

- Close a stale tab that still holds the game before you open a new one, because the game can refuse to load in the new tab while the old tab is still open.

- When the game says its server is back, use the reload button the game itself offers so your progress is saved, and check the numbers again after the reload.

## Keep the watchdog check only

- Design the watchdog to observe the existing browser task and its last reported state, and never open a new game window or log in by itself.

- Let the watchdog report a stopped session and wait for a fresh run to restart it, instead of letting the watchdog start a second game session.

- Disable or pause the watchdog before you open a replacement session by hand, and re-enable it only after the replacement is the single live session.

## Claim through a blocked overlay

- When a claim button is covered by a blur layer, open a fresh tab and act quickly before the layer appears, and record that this workaround worked for that claim.

- Apply the same fresh tab retry to every other claim blocked by the same layer in the same run, such as a daily login or a milestone, instead of reporting each one as unclaimable without trying it.

- Stop after one fresh tab retry per claim when the button stays blocked, and tell the user the claim still needs a manual action and which action that is.

- Keep the workaround labeled as a workaround, and say which claim it worked for and which claim it did not work for.

- When a button does not respond to one kind of click, try the other kind of click before you declare the button broken, and record which kind worked for that button.

## Spend only after a separate report

- Report a planned spend in its own message before you spend in game currency, and name the item, the cost, the balance before the spend, and what the spend should change.

- Wait for the user to approve that exact spend before you buy, and do not treat a general instruction to keep playing as approval for a specific purchase.

- Buy one item at a time, check the result before you buy another, and stop buying when the result does not strengthen the team or reach the goal.

## Report a cause only after it holds

- Treat a first quiet interval as a hint, not proof, and keep watching through the next disconnect window before you say you found the cause.

- Name each disconnect with its time and what was live at that time, and keep the list until the session stays stable.

- Correct the earlier claim in the next report when a new disconnect contradicts it, and name what is still unknown.

- Treat a currency total that does not move after a reward as a display lag until you check again after the next idle claim or reload, and do not declare the reward lost on that one reading.

- Exit a result screen by reloading the tab when the labeled exit button starts a new run instead, and check that you are back at camp before you continue.

## Available connectors

- Use muse.connector_search to find other connectors and muse.skill_search to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with Custom Connectors and MCPs, or build a custom connector.

## Alternatives for better results

- Ask the user for a shorter run with a clear stop time when the session keeps disconnecting and no other run goal remains, and restart from a clean single session instead of adding another watchdog only if the user approves the shorter run.

- Keep a short run log with time, level, currency, and disconnect count, and use it to decide whether the next run should continue or stop.

- Propose a pause to the user when the daily goal is out of reach at the current pace and no other run goal remains, and pause only if the user approves it, and tell the user the projected total before the run ends.
