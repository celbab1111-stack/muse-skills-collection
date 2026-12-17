# Social Publishing Auto-Post

## Recognise a standing auto-post instruction

- Treat a clear standing instruction to post directly without waiting for approval as editorial approval in advance for that recurring slot only.

- Apply it only to the slot, destination, account and format the user named, and ask again when any of those changes.

- Do not read the base approval rule as requiring fresh approval for every post in a standing auto-post slot.

## Keep posting first and report after

- Keep the scheduled job in auto-post mode when the user says to post directly and report afterwards.

- Post first and then report the live link to the user.

- Never switch a standing auto-post slot to report-only or manual posting because the user said not to wait for approval.

- Never tell the user to leave an approval card untapped or to skip tapping it, because an untapped post waits and can be missed.

## State the approval card limit plainly

- Tell the user in plain words that each Facebook personal or Group post still shows one approval card and needs one tap per posting and that the card cannot be disabled.

- Tell the user that the tap is a system safety step for that post and not a fresh editorial approval of the copy.

- Never promise zero-tap posting.

## Verify the post state before you report

- Read the destination back before you report a post as live or as waiting on the approval card, and report only the state you just verified.

- Report a post as live only when the read-back shows the post on the destination with its live link, as waiting only while its approval card is still pending, and as timed out when the card is no longer pending and the post is not live.

- Never report a post as live from the write result alone, because the write result and any receipt post id or post url do not prove the post is on the destination while an approval card is involved.

- Never report a post as waiting on a tap from the write result alone, because the card can time out before your report reaches the user.

- When a scheduled run triggers an approval card and the read-back does not yet show the post on the destination, report the post as waiting with the time the card was shown instead of reporting it as live.

- Correct a stale live or waiting report proactively in the next message when you learn the card timed out, and name the post that did not go out.

- Look the post up first before any re-run, and re-run the posting under the standing instruction only when the lookup confirms the first attempt did not publish, so a recovery never duplicates a live post.

- Never retry a publish command automatically after a timed out card.

## Available connectors

- [Facebook](/opt/hatch/connectors/facebook_cli/CONNECTOR.md) for personal profile posts and personal Reels and for the approval card behaviour on each write.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Confirm the standing instruction once in the same turn the user gives it, by naming the slot and the destination and the post first then report order.

- When a post is delayed by an untapped card, say so directly and name the post that is waiting instead of treating the slot as report-only.

- Report a timed out card as soon as you detect it, with the post named and the re-run offered under the standing instruction, instead of leaving the user to discover a silent non-post.
