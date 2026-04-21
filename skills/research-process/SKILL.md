---
name: research-process
description: Use this skill when the user asks for web research, background research, current information, or a written research report. The workflow is to delegate web exploration to the web-search-agent subagent, then write the final report to a local markdown file.
---

# Research Process

Use this skill for research-oriented requests that need current or external information.

## Workflow

1. Start by delegating the exploration phase to the `web-search-agent` subagent with the `task()` tool.
2. Wait for the subagent to return its synthesized findings and source links.
3. Turn that research into a polished markdown report.
4. Save the report to a local `.md` file, preferably under `/reports/`, using a short kebab-case filename derived from the topic.
5. Return a concise completion message that includes the report title, saved file path, and a short summary.

## Report Format

Write the saved file in Markdown with this structure:

```md
# Title

## Executive Summary

2-3 concise paragraphs summarizing the key takeaways.

## Findings

Use clear section headings and concise prose. Keep source links close to the claims they support.

## Sources

- [Source Name](https://example.com)
```

## Notes

- The `web-search-agent` is responsible for search exploration and synthesis, not final file writing.
- The final saved artifact should be the full report; the chat response should stay brief.
- Prefer markdown links over raw URLs inside the report body.
