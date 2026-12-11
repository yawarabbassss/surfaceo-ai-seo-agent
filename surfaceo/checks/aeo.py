"""Answer Engine Optimization: is content shaped for featured snippets, PAA, voice and AI answers?"""
from __future__ import annotations

from ..findings import Finding


def run(site, **_) -> list[Finding]:
    F: list[Finding] = []
    content_pages = [(u, pd) for u, pd in site.pages.items() if pd.status == 200 and pd.word_count >= 400]
    if not content_pages:
        return F
    any_q = False
    for url, pd in content_pages:
        qs = pd.question_headings
        if qs:
            any_q = True
            if pd.answer_after_question < max(1, len(qs) // 2):
                F.append(Finding("questions-without-answers", "aeo", "medium",
                                 f"{len(qs) - pd.answer_after_question} question headings lack a direct answer", url,
                                 " | ".join(qs[:3]),
                                 "Put a 40–60 word direct answer (or a list/table) right under each question heading."))
            if len(qs) >= 3 and "FAQPage" not in pd.types:
                F.append(Finding("faq-without-schema", "aeo", "low", "Q&A content without FAQPage schema", url, "",
                                 "Mark visible Q&As with FAQPage JSON-LD to make them machine-readable.", fixable=True))
        elif pd.word_count >= 800:
            F.append(Finding("no-question-headings", "aeo", "low", "Long page with no question-style headings", url, "",
                             "Rephrase some H2/H3s as the questions people actually ask (check GSC queries and People Also Ask)."))
        if pd.word_count >= 900 and pd.lists == 0 and pd.tables == 0:
            F.append(Finding("no-structured-blocks", "aeo", "low", "No lists or tables on a long page", url, "",
                             "Add steps, comparison tables or bullet summaries — easy for snippets and AI to lift."))
    if not any_q:
        F.append(Finding("no-qa-content", "aeo", "medium", "No question-and-answer content on the site", site.base, "",
                         "Create FAQ sections on service pages answering real customer questions."))
    return F
