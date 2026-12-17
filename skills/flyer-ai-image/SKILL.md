---
name: flyer-ai-image
description: Create a banner or flyer as one single AI-generated image in the ChatGPT/GPT style, with brush strokes, food photography, and a painterly layout, for maximum visual impact on social media. Use when the user asks for the GPT style or a striking story flyer and accepts that the text is baked into the picture.
---

# Flyer AI Image

## Choose this skill

- Use this skill when the flyer is for a WhatsApp story or a social post and visual impact matters most.
- Use it when the user asks for the ChatGPT or GPT style, a painterly look, brush strokes, and food photography in one image.
- Use it when the text can be checked after generation and a second attempt is acceptable.
- Read the other flyer skill before deciding: `flyer-exact` renders text natively in code for exact, editable work. Do not mix the two methods in one file.
- When the context is unclear, ask one short question before building, and name the two choices in plain words: one AI image, or exact text.

## Get the facts first

- Ask for the facts that change the flyer, and nothing else: title, items with prices grouped as the user lists them, date and time, place or link, contact and call to action, size, and colours or logo if supplied.
- Use only the facts the user supplied. Never invent a price, a date, a phone number, or a dish.
- Keep the user's spelling for menu names and prices in the prompt, even when it looks like a typo, unless the user asks for a correction.
- Count every item before generating, and keep the grouped list ready for the visual check afterwards.
- Follow supplied branding exactly when the user uploads a logo, a colour, or a template. Use the default maroon and cream system only when the user gives no branding.
- Do not put the user's personal name on a class or announcement graphic unless the user explicitly asks for it.

## Generate one image

- Build one prompt from the template in `references/prompt-template.md`, filling every placeholder with the user's facts and nothing else.
- Pass the supplied logo as a reference image, and say in the prompt to place it at the top center.
- Name the size in the prompt: a WhatsApp story is 9:16, 1080 by 1920, a square post is 1:1, and a wide banner states its own ratio.
- Describe the look in the prompt: dominant colours, gold accents, green leaves, rough brush-stroke shapes, and appetizing food photography at the top and bottom.
- List every group and every item with its price in the prompt, and add the instruction to keep every name, price, and the phone number exactly as written, with no other text.
- Make one generation first. Do not generate several versions in parallel and pick silently.

## Check before delivery

- Look at the generated flyer yourself before showing it, and read every word in it.
- Check every name, price, date, and the phone number against the user's list, one by one, and count the items.
- Name any misspelling, wrong price, or cut-off text plainly in the handover, even when the flyer looks beautiful.
- Do not claim the text is exact when you have not checked it, and do not hide a typo behind praise for the look.
- Convert the result to PNG when the generator returns another format, and check the final size before delivery.
- Deliver the PNG, name its size, and offer one next adjustment. A revision is a new generation, not an edit of the words in place, so say so.

## Proven example

- sebuah kedai makanan story flyer v3, 1152 by 2048, maroon and cream, logo at the top, 4 food photos, 28 menu items in 6 groups, phone number and shop name in the footer, generated as one image and checked item by item: all 28 names and prices and the phone number were correct on the first generation.
- The v3 file lives with the user's flyer files. Reuse the prompt shape and the verification steps, not the old menu, for a new flyer.
