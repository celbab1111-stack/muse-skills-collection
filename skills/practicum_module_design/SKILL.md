# Practicum Module and Project Design

## Start from the existing module

- Search the workspace for the existing practicum module before you claim a module is missing.

- Read the matching module in full and note its stack and its version before you write anything new.

- Offer the user a choice between extracting the module as it stands and rewriting it, and follow the choice the user makes.

- When the user supplies a module file of their own, convert it word for word into the format they asked for and do not rewrite its wording.

- Leave dates and deadlines blank unless the user supplies them.

## Build offline first with the locked stack

- Use only the stack the existing module uses for the module and the deck and the project, so a Bootstrap only module never gains Tailwind in any of them.

- Lock the version the existing module names, and for Desain Web that version is Bootstrap 5.3.3.

- Install the stack with the package manager first and keep the files local, so the module and the project run without a network connection.

- Treat a CDN link as a comparison only, never as the main route, because the Muse preview blocks CDN files and the page then looks unstyled.

- Build a local copy with local CSS and JavaScript whenever the preview must show the real styling.

- Use relative paths in every file and never use an absolute path.

## Write steps students can verify

- Write every step in direct practical Bahasa Indonesia.

- Give each step the result the student should see and one check that proves the step worked.

- Build the troubleshooting table from errors that actually happened, and name the cause and the fix for each one.

- Close the module with a checklist and tasks and a summary and references.

- Keep the language plain and cut any step that does not change what the student can do.

## Build the deck with the deck skill first

- Load the deck_design skill at `~/workspace/...` before you build or rebuild any deck in the teaching package, and follow its template choice and layout variation method instead of restyling a deck ad hoc.

- Never substitute a web app style reference for the deck method unless the user asks for that exact style in the deck.

- Keep every deck native and editable with real text boxes and shapes, and never deliver an image only deck.

- Render the finished deck to PDF and look at every page before delivery, because the PDF is the phone readable copy while the PPTX stays editable.

- Name the deck template or visual system you used in the handover message so the user can see the deck skill was applied.

## Build the complete project and check it

- Build a complete project with five to six sections and no custom CSS, including price and contact and a form.

- Add accessibility to the project with labels and a skip link and keyboard navigation.

- Check that every project file opens and renders locally before you deliver it.

- Check that the deck uses the same stack as the module and that no forbidden framework name appears in it.

- Deliver the module and the project and the deck together, and name what you verified in your handover message.

- Do not build an answer key or a finished project file unless the user asks for one.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Ask the user whether to extract the existing module as it stands or to rewrite it for the new pertemuan when the choice is unclear.

- Offer the CDN route as a comparison after the local route works, so students see both without depending on the network.

- Offer to build the answer key project after the module is approved, rather than building it unasked.
