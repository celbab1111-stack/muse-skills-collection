---
name: flyer-exact
description: Build a banner or flyer with all text rendered natively in code so every name, price, date, and phone number is exact and editable. Use when accuracy, print, or easy revision matters more than a painterly AI look, or when the user asks for the exact-text version.
---

# Flyer Exact

## Choose this skill

- Use this skill when the text must be exact: prices, dates, phone numbers, names, and addresses.
- Use it for print, for a flyer that will be revised often, or when the user asks for an editable version.
- Use it when the user has not said the flyer is only for a social story and visual wow matters most.
- When the context is unclear, ask one short question before building, and name the two choices in plain words: exact text, or one AI image.
- Read the other flyer skill before deciding: `flyer-ai-image` is the single AI image version. Do not mix the two methods in one file.

## Get the facts first

- Ask for the facts that change the flyer, and nothing else: title, items with prices, date and time, place or link, contact and call to action, size, and colours or logo if supplied.
- Use only the facts the user supplied. Never invent a price, a date, a phone number, or a dish.
- Keep the user's spelling for menu names and prices, even when it looks like a typo, unless the user asks for a correction.
- Keep a count of every item as you build, and check the count against the user's list before delivery.
- Follow supplied branding exactly when the user uploads a logo, a colour, or a template. Use the default maroon and cream system only when the user gives no branding.
- Do not put the user's personal name on a class or announcement graphic unless the user explicitly asks for it.

## Build with native text

- Render every word with code, using Pillow, HTML, SVG, or PPTX, never as part of a generated picture.
- Generate pictures only for food or background art, with no text in them, then place the native text over or beside them.
- Use the supplied logo file as it is. Crop only its icon part when the full logo would duplicate the name text at a small size, and say what was cropped.
- Group long lists under short category headers, and keep the original order inside each group unless the user asks for a regrouping.
- Keep one size for the whole job: WhatsApp story is 1080 by 1920, a square post is 1080 by 1080, and a wide banner states its own width and height before building.
- Check every row for overlap with code before rendering, using measured text widths, not by eye alone.
- Keep the phone number on one line, in one size, and never split it across lines.

## Check before delivery

- Look at the rendered flyer yourself before showing it.
- Check every name, price, date, and the phone number against the user's list, one by one.
- Check that no text is cut off, overlapped, or hidden behind a photo or a footer.
- Check that the logo is present and readable, and that the footer is fully inside the canvas.
- Deliver the PNG, name its size, and list any spelling the user supplied that was kept as written.
- Offer one next adjustment, such as regrouping, a larger logo, or a colour change, and stop there.

## Proven example

- sebuah kedai makanan story flyer v2, 1080 by 1920, maroon and cream, 28 menu items in grouped columns, 4 AI food photos with native text, built with Pillow and checked visually twice, including a fix for a note that was clipped by a card border.
- The v2 file and its food photos live with the user's flyer files. Reuse the grouping and the verification steps, not the old menu, for a new flyer.
