---
name: aeo
description: Answer Engine Optimization with Surfaceo — win featured snippets, People Also Ask, voice answers and AI answer extraction by restructuring content into clear question-and-answer blocks, lists, tables and FAQ schema. Use for snippets, PAA, FAQ sections, voice search or "AEO tips".
---

# AEO — be the extractable answer

## Find the questions (real data first)
1. GSC queries: `search_data_opportunities` → `question_queries` (or `surfaceo insights --gsc queries.csv`). These are questions you already get impressions for.
2. Competitor/keyword tools, if connected (Ahrefs/Semrush "questions" reports). Pass rows in; don't invent volumes.
3. Sales/support questions from the user.

## Audit
`surfaceo audit <url> --checks aeo,geo,schema` → `questions-without-answers`, `no-question-headings`, `no-structured-blocks`, `faq-without-schema`, `no-qa-content`.

## Write answer blocks
- Use the question as an H2/H3, phrased the way people actually ask it.
- Put a **40–60 word direct answer** in the first paragraph under it. Lead with the answer, then the qualifier.
- Use steps → ordered list, options → table, and definitions as "X is …".
- Add depth after the answer block, not before it.
- Put an FAQ section on each service page: 4–8 real questions, with FAQPage JSON-LD that matches the visible text (`generate_schema("FAQPage", {"faqs": [...]})`).
- One page per intent. Don't create thin pages for each question. Group related questions on the strongest page.

## Output format
For each target page give: the target questions (with their data source), the current state (evidence), and ready-to-paste answer blocks plus FAQ schema. Offer `seo-fix` to apply the schema.
