---
name: data-report
description: Turn the user's spreadsheet or CSV data into a verified short report of 2-5 slides or a one-page infographic, with charts that match the data and every number traceable to the source file. Use when the user asks for a report, recap, or infographic from data they supply.
---

# Data Report from Supplied Data

## Understand the request

- Start from the file the user supplied and the question the report must answer.
- Build the slide version when the user names no format, and offer the infographic version after delivery.
- Keep the report short, between two and five slides, unless the user asks for more.
- Ask only for what changes the numbers, such as what a column means or which rows count.
- Never ask for branding details the user did not mention, and follow the deck-design skill for themes and supplied branding.

## Read and profile the data

- Read only the file the user supplied for this report.
- Run `scripts/profile_data.py` on the file before computing anything, and read its full output.
- Check the row count, the columns, the missing values, and the coverage period the data actually spans.
- Confirm what each column means from its header and its values before using it.
- Carry data quality problems into the report as caveats, such as missing values, duplicates, or inconsistent labels.
- Never invent rows, fix values silently, or fill gaps with guesses.

## Compute honestly

- Compute every number from the file with code, and keep the computation output as evidence.
- Recheck the arithmetic before delivery, so parts sum to the whole and percentages sum to 100 within rounding.
- Round consistently across the report, and state the rounding and the coverage period on the data slides.
- Label small samples as small, and never present two points as a trend.
- Keep facts and interpretation apart, so charts carry facts and takeaway lines carry the reading of those facts.
- Aggregate personal data by default, and include row level names or identifiers only when the user explicitly asks for them.

## Choose the visual

- Give each slide one message and each chart one comparison.
- Pick the chart type from `references/chart-guide.md` by the shape of the data.
- Prefer native editable charts in the slide file for simple bar, line, and donut charts.
- Use a rendered chart image only when the styling needs more than native charts allow, and keep the underlying numbers in the notes or an appendix slide.
- Label every axis, show the values on the chart, and note the source file and coverage on each data slide.
- Use the deck-design skill for layout, theme choices, and visual consistency.

## Build the report

- Build two to five slides: a title slide, one finding per slide, and a closing slide with the takeaway or next step.
- Build an infographic as a single page, with the headline finding largest, supporting charts below it, and the source line at the foot.
- Render the finished deck with LibreOffice to PDF and look at every page before delivery.
- Check that no number on a slide disagrees with the profiler output and the computation evidence.
- Deliver the slide file and the PDF, plus a PNG for an infographic.
- Name the source file and its coverage in your handover message, and list the caveats that affect the reading.

## Sources

- Put the source file name and coverage period on every slide that shows numbers.
- Keep the raw file private, and never paste row level personal data into slides unless the user asks for it.
