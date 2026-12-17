# Motion Reels and Clipper Production Rules

## Choose the route first

- Treat news as cut only and cut a 30 to 60 second statement from the source video.

- Treat a GitHub repo, tool or app as original motion and generate a new code rendered video about it, and never re-upload or cut the source video for that topic.

- Treat a story, motivational or emotional topic as generated video with real moving images, and never render it as text slides.

- Treat the word generate from the user as a request for true AI generated moving images, and never substitute motioned still photos, a slow pan over a photo, or text slides for that request.

- Treat a product or food promo where the user says generate as the generated video route, even when still photos of the product are available.

- State plainly before you render when the chosen generated video route cannot produce usable moving images, and confirm the route with the user instead of delivering motioned stills as generated video.

- Use a text model the user names for a video task only for the script or narration, and state plainly that a text model cannot generate moving images before you pick the video route.

- Check a generated test clip at full size before you present it as a finished promo, and report a low resolution or visibly poor clip as a test result rather than a finished video.

- Confirm the form with the user before you spend a render when the topic is not clearly a repo or tool explainer, because a wrong form video gets deleted and the render is spent twice.

- Accept a link alone from the user for either route.

- Check Threads for GitHub repos people are talking about when you need a trending repo topic.

## Keep the approved templates

- Use the video-shotcraft workflow for GitHub repo and tool videos (adopted by the user 2026-11-30 after the AutoClip trial — "Ini yang selama ini saya cari"): screenshot the real GitHub or product page headless at 2x plus element crops, animate with shotcraft shot recipes (PageCam-style zoom and pan over the real page, title cards, DigitRoll for numbers), TTS narration over ducked SFX, portrait 720x1280. Keep one idea per scene and big readable text. The repo is video material only — never install or run it, and its honest limits must appear in the narration or caption.

- Use the same video-shotcraft workflow for the academic-series knowledge episodes (extended by the user 2026-11-30): find the real source visuals yourself — the tool's official site, docs and app pages, plus related YouTube pages as context — screenshot them headless, and combine them with shot recipes and TTS narration. Never lift YouTube video footage into an explainer; that is the clipper route for news. Keep the MiniMind clarity essence: one idea per scene, big readable text.

- Vary the palette between repo videos (dark slate, navy, maroon, emerald or teal, purple, warm orange or cream — keep contrast), and pick a different colour each time.

- Keep the flat UI essence unchanged, and do not replace it with a voxel diorama, a flying camera, karaoke captions or other heavy animation.

- Use Hisvill Dark Minimal as the approved variation for a comparison topic.

## Generate story video and fit the narration

- Generate one short clip per scene for a story or motivational video through the generated video route the user approved, then stitch the clips into one vertical video.

- Write one short narration per clip and measure the spoken length against that clip slot before you stitch, and shorten the line until it fits inside the slot.

- Never lay one long multi scene narration across short clips, because the voice runs past the slot and overlaps the next scene.

- Listen to the stitched video from start to finish before delivery and confirm no narration overlaps and no scene sounds doubled.

## Balance the frame and render the kicker cleanly

- Spread the content evenly down the frame and do not crowd it in the top half while the lower half stays empty black space.

- Render the kicker with one slash separator only and read the literal text before delivery so a doubled slash never ships.

- Check the original reference frame before you change a visual standard after a user correction, and do not overshoot to a larger or bolder version.

## Cut clips and apply the watermark

- Skip burned subtitles entirely when the source already carries large kinetic text on screen.

- Crop portrait video to follow the subject, and add an opening title card and a closing card to every clip.

- End every clip at a complete sentence boundary from the transcript — start at a sentence start and finish at a full sentence end, never cut mid-sentence or mid-word (user rule 2026-11-30). If the last sentence runs long, move the end point to the previous or next sentence end inside the 30–60 second range.

- Fade out audio and video across the last second so the ending is smooth, on top of the animated closing card.

- Animate the closing card with a fade out so the ending never reads as frozen or hanging.

- Place the watermark at the top right of every video and every clip, using the text FB: RIFKI DWI KURNIAWAN.

- Render the watermark as style A pill badge, chosen by the user on 2026-12-05: a fully rounded semi-transparent black pill, a yellow accent dot on the left, and the text in bold white inside it, with generous padding on all sides. It must read clearly on a phone on light and dark backgrounds and must not cover the subject face. This replaces the earlier small plain monospace text style, which the user judged too plain.

- In the FlatUI template the watermark is the header microLabel itself, so do not add an overlay on top of it. Style that microLabel with the same pill badge treatment when the template allows it.

- Apply the same pill badge watermark style to the Hisvill, News and Maliki templates.

- Extract frames before you hand a video over, and check that the watermark reads clearly, the kicker has one slash only, and the content is balanced down the frame.

- Check frames from the last 3 seconds before delivery and confirm the picture is still moving or fading, never frozen.

## Make the thumbnail before you post

- Build the dramatic cover thumbnail at the start of the episode and hold the post until the thumbnail is ready.

- Use a big headline and a teasing sub headline that hooks without spoiling the content.

- Use the main person or subject photo from a source frame when one exists.

- Rotate the thumbnail style between episodes so the cover does not repeat the same look.

- Check the thumbnail frame before delivery and confirm the text reads clearly on a phone and the subject face is not covered.

## Post to the right place

- Post every Reel to the personal profile pemilik akun only, and never post it to a Page.

- State plainly that each post still needs one tap on the system approval card.

## Available connectors

- [Facebook](/opt/hatch/connectors/facebook_cli/CONNECTOR.md) for personal profile Reels.

- [Threads](/opt/hatch/connectors/threads/CONNECTOR.md) for finding trending GitHub repos.

- [GitHub](/opt/hatch/connectors/github/CONNECTOR.md) for verifying a repo.

- [Kaggle](~/workspace/...) for running heavy generated video jobs on free GPU.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with Custom Connectors and MCPs, or build a custom connector.

## Alternatives for better results

- Show several reference styles for the user to choose before a redesign.

- Stop at the first stop signal from the user after a correction.
