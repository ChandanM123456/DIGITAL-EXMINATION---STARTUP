"""
AI Grading Engine — suggests marks for written/code answers.
No external API. Uses keyword matching, length analysis,
structure detection, and relevance scoring.
"""
import re
import math


def suggest_marks(question: str, answer: str, max_marks: int) -> dict:
    """
    Returns:
        {
          suggested_marks: int,
          confidence: str,       # High / Medium / Low
          percentage: float,
          reasoning: list[str],  # bullet points explaining the suggestion
          breakdown: dict        # sub-scores
        }
    """
    if not answer or not answer.strip():
        return {
            "suggested_marks": 0,
            "confidence": "High",
            "percentage": 0.0,
            "reasoning": ["No answer provided."],
            "breakdown": {}
        }

    q_lower = question.lower()
    a_lower = answer.lower()
    reasoning = []

    # ── 1. Length score (0–25 pts) ─────────────────────────
    word_count = len(answer.split())
    if max_marks <= 2:
        ideal_words = 30
    elif max_marks <= 5:
        ideal_words = 80
    elif max_marks <= 10:
        ideal_words = 150
    else:
        ideal_words = 250

    length_ratio = min(word_count / ideal_words, 1.5)
    if length_ratio >= 1.0:
        length_score = 25
        reasoning.append(f"Good length ({word_count} words — meets expected depth).")
    elif length_ratio >= 0.6:
        length_score = int(25 * length_ratio)
        reasoning.append(f"Moderate length ({word_count} words — could be more detailed).")
    else:
        length_score = int(25 * length_ratio)
        reasoning.append(f"Short answer ({word_count} words — insufficient depth).")

    # ── 2. Keyword relevance score (0–40 pts) ──────────────
    q_keywords = _extract_keywords(q_lower)
    a_keywords = _extract_keywords(a_lower)
    matched = q_keywords & a_keywords
    if q_keywords:
        kw_ratio = len(matched) / len(q_keywords)
    else:
        kw_ratio = 0.5
    keyword_score = int(40 * min(kw_ratio * 1.5, 1.0))

    if kw_ratio >= 0.7:
        reasoning.append(f"Strong keyword coverage ({len(matched)}/{len(q_keywords)} key terms addressed).")
    elif kw_ratio >= 0.4:
        reasoning.append(f"Partial keyword coverage ({len(matched)}/{len(q_keywords)} key terms).")
    else:
        reasoning.append(f"Low keyword relevance ({len(matched)}/{len(q_keywords)} key terms found).")

    # ── 3. Structure score (0–20 pts) ──────────────────────
    structure_score = 0
    has_paragraphs = len([p for p in answer.split('\n') if p.strip()]) > 1
    has_numbers    = bool(re.search(r'\d+', answer))
    has_formula    = bool(re.search(r'[=+\-*/^√∑∫]', answer))
    has_code       = bool(re.search(r'def |class |import |#include|public |print\(|console\.log', answer))
    has_points     = bool(re.search(r'^\s*[\-\*\•\d]+[\.\)]\s', answer, re.MULTILINE))

    if has_paragraphs:  structure_score += 8;  reasoning.append("Well-structured with multiple paragraphs.")
    if has_numbers:     structure_score += 4
    if has_formula:     structure_score += 5;  reasoning.append("Includes formulas/equations.")
    if has_code:        structure_score += 8;  reasoning.append("Contains code implementation.")
    if has_points:      structure_score += 5;  reasoning.append("Uses bullet points / numbered list.")
    structure_score = min(structure_score, 20)

    # ── 4. Completeness score (0–15 pts) ───────────────────
    completeness_score = 0
    question_words = set(re.findall(r'\b\w{4,}\b', q_lower))
    answer_words   = set(re.findall(r'\b\w{4,}\b', a_lower))
    overlap = len(question_words & answer_words) / max(len(question_words), 1)
    completeness_score = int(15 * min(overlap * 2, 1.0))

    if overlap >= 0.5:
        reasoning.append("Answer directly addresses the question.")
    elif overlap >= 0.25:
        reasoning.append("Answer partially addresses the question.")
    else:
        reasoning.append("Answer may not fully address the question.")

    # ── Total ───────────────────────────────────────────────
    total_pct = (length_score + keyword_score + structure_score + completeness_score) / 100.0
    total_pct = min(total_pct, 1.0)

    # Apply slight penalty for very short answers
    if word_count < 10:
        total_pct *= 0.4
        reasoning.append("Significant penalty: answer is too brief.")

    suggested = round(total_pct * max_marks)
    suggested = max(0, min(suggested, max_marks))

    # Confidence
    if total_pct >= 0.75 or total_pct <= 0.25:
        confidence = "High"
    elif total_pct >= 0.5:
        confidence = "Medium"
    else:
        confidence = "Medium"

    return {
        "suggested_marks": suggested,
        "confidence": confidence,
        "percentage": round(total_pct * 100, 1),
        "reasoning": reasoning,
        "breakdown": {
            "length":       length_score,
            "keywords":     keyword_score,
            "structure":    structure_score,
            "completeness": completeness_score,
        }
    }


def _extract_keywords(text: str) -> set:
    """Extract meaningful keywords, removing stopwords."""
    stopwords = {
        'the','a','an','is','are','was','were','be','been','being',
        'have','has','had','do','does','did','will','would','could',
        'should','may','might','shall','can','need','dare','ought',
        'used','to','of','in','on','at','by','for','with','about',
        'against','between','into','through','during','before','after',
        'above','below','from','up','down','out','off','over','under',
        'again','further','then','once','and','but','or','nor','so',
        'yet','both','either','neither','not','only','own','same',
        'than','too','very','just','because','as','until','while',
        'this','that','these','those','i','me','my','we','our','you',
        'your','he','she','it','they','them','their','what','which',
        'who','whom','how','when','where','why','all','each','every',
        'both','few','more','most','other','some','such','no','any',
    }
    words = re.findall(r'\b[a-z]{3,}\b', text)
    return {w for w in words if w not in stopwords}


def bulk_suggest(answers: list) -> list:
    """
    answers: list of dicts with keys: question, answer_text, marks (max)
    Returns same list with 'ai_suggestion' added to each.
    """
    result = []
    for a in answers:
        suggestion = suggest_marks(
            a.get("question", ""),
            a.get("answer_text", ""),
            a.get("marks", 1)
        )
        a["ai_suggestion"] = suggestion
        result.append(a)
    return result
