---
name: photo-edit
description: Edit a supplied photo with one small instruction-based pass at a time, keeping faces, identity, and detail unchanged and the result looking natural, not AI-generated. Use when the user asks to edit, brighten, or fix a photo they uploaded.
---

# Photo Edit

## pengguna rule

- Keep every face unchanged and keep facial detail intact.
- Make the result look natural, like a real photo, not edited or AI-generated.
- Do not darken skin. When brightening, brighten skin gently and evenly, never bleach it or change its tone.
- Never invent people, objects, or text that were not in the photo.
- Work from the photo the user supplied for this edit, never from memory of another photo.

## One edit per pass

- Do exactly one change in each pass.
- Chain two or three short passes instead of one compound request.
- Resume the previous result for the next pass instead of starting again from the original, so identity and detail drift less.
- Stop when the user is happy. Do not keep polishing on your own.

## Write the edit instruction

- Use one sentence in this shape: one change, then a keep list.
- Example shape: Replace the change with the requested change and list only what must stay the same.
- The official Qwen example is: Replace the man's hat with a dark brown beret and keep smile, short hair, and gray jacket unchanged.
- Keep the list short and local. Name only the things that could drift in this pass, such as face, expression, pose, clothing, and background.
- For a large change, such as swapping a scene or a person, do not rely on a keep list. Describe only what changes, in positive terms, and do one pass at a time.
- For multi-image edits, name the person or thing, not the picture number, and say which picture supplies identity and which supplies the scene or outfit.
- Mentioning the face in a large edit can invite a repaint, so scope the request to the change itself when the face must stay untouched.

## What AI editing cannot promise

- An instruction edit re-synthesizes the image. It does not preserve untouched pixels byte for byte.
- When an area must stay exactly the same, use a mask or crop and stitch the original area back in, instead of relying on words alone.
- Say this plainly before promising an exact preservation, and check the result visually before delivery.

## Check before delivery

- Look at the result yourself before showing it.
- Check faces, skin tone, hands, clothing, and any text in the image against the source photo.
- Check that only the requested change happened and that nothing else drifted.
- Show the edited image on its own line, say in one or two sentences what changed, and offer one next adjustment.
- Do not claim a visual check you did not perform.

## Models behind this skill

- Read `references/models.md` when the user asks which model to use, when local or free use matters, or when a commercial use is planned.
- Default to the built-in Muse image edit for a quick edit in chat.
- Recommend Qwen-Image-Edit-2511 when identity and face consistency matter most and a free or commercial use is needed.
- Recommend Bria Fibo 2.0 only for non-commercial use, and FLUX.1 Kontext Dev only for non-commercial use, and name the licence limit before recommending either.
