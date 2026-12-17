# Journal Shortlist Verification

## Build the shortlist

- Start from the campus guide and the supervisor requirement before searching. Note the age limit for prior studies, the number of journals per variable or topic, and any rank requirement such as Sinta 1 to 3 or Scopus Q1 to Q3.

- Search with the free research connectors first and save their quota. Prefer open access articles so the student can read the full text later.

- Verify every candidate before it enters the list. Check that the DOI resolves to the article, that the authors are real and match the article page, and that the year and journal name match.

- Drop a candidate whose authors or existence you cannot verify, and record the reason. One journal fewer is better than one unverifiable entry.

- Keep a short reserve list of verified candidates per variable or topic. Use it to refill a slot when a candidate fails verification or a rank check.

## Verify journal rank live

- Check the rank live for every journal you state a rank for. Never state a Sinta level or a Scopus quartile from memory or from an old accreditation note.

- Name the index system beside every rank. A journal can hold different quartiles in Scopus, SCImago and Web of Science at the same time, so write which system the quartile comes from.

- Check the validity period of an Indonesian accreditation. A Sinta level can be downgraded by a later decree, and an expired accreditation period no longer counts for current volumes.

- Treat a conference proceeding as a conference, not as a journal. Do not count it toward a journal rank requirement even when the publisher is well known.

- Record what you checked for each rank, such as the decree number and the volume range it covers. Keep that note with the shortlist so the claim can be rechecked quickly.

- Correct a wrong rank in the same turn you learn it is wrong. Refill the affected slot from the reserve list and recheck the rest of the list for the same error.

## Check full text access

- Sort every article into one access class. Use direct PDF, article page with a download link, blocked for automated fetching, or server unreachable.

- Treat blocked automated fetching as an access route problem, not as proof the article is closed. Many open access publishers block scripts while the article page stays open in a browser.

- Download the PDFs you can reach and verify each file opens. List the rest by DOI for manual browser download and give the exact counts of each class.

- State the abstract caveat up front when a summary is written from abstracts. Tell the student to read the full text of every cited article before the final draft.

- When asked for evidence sentences, quote the result sentence verbatim from the PDF and give its page. Do not paraphrase a result you present as a quote.

## Present the result

- Summarize each journal with its problem, method, main finding, relevance to the thesis and difference from the proposed research. Keep the summary tied to what the article actually reports.

- Close with a state of the art comparison and a bibliography in the campus format. Follow the campus guide for citation style instead of a default style.

- Put open caveats on the front page of the deliverable. Name any article verified from its abstract only, any rank checked against a decree, and any PDF still to be fetched manually.

## Available connectors

- [Consensus](~/workspace/...) for searching peer reviewed papers by research question.

- [OpenAlex](~/workspace/...) for searching scholarly works and authors and for checking article metadata.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Websites

- [doi.org](https://doi.org/) for resolving a DOI to its article page. Carry the full DOI into `browser.browse` and verify the title, authors and year on the page it lands on.

- [SCImago Journal Rank](https://www.scimagojr.com/) for a second quartile reading beside Scopus. Carry the journal name into `browser.browse` and verify the quartile and its year there.

## Alternatives for better results

- Ask the supervisor which index system counts before building the list. A requirement that accepts SCImago or Web of Science quartiles widens the pool of usable journals.

- Search one variable or topic at a time and finish its verification before moving on. Small verified batches keep errors from spreading across the whole list.
