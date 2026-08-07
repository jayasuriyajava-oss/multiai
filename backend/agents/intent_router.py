"""
backend/agents/intent_router.py
────────────────────────────────────────────────────────────────────────────
Fast Intent Router — classifies every user message before routing it
to either the conversational responder or the full analytics pipeline.

Priority order:
  1. Deterministic fast-path  (O(1), zero LLM calls) — common greetings / thanks
  2. Keyword scan             (O(n), zero LLM calls) — data-related words
  3. Fallback                 ANALYTICS (conservative default for edge cases)
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


class IntentCategory(str, Enum):
    GREETING              = "GREETING"
    CASUAL_CONVERSATION   = "CASUAL_CONVERSATION"
    HELP                  = "HELP"
    DATASET_ANALYTICS     = "DATASET_ANALYTICS"
    DATASET_LOOKUP        = "DATASET_LOOKUP"
    VISUALIZATION_REQUEST = "VISUALIZATION_REQUEST"
    ANOMALY_ANALYSIS      = "ANOMALY_ANALYSIS"
    FORECAST_REQUEST      = "FORECAST_REQUEST"
    FOLLOW_UP_ANALYTICS   = "FOLLOW_UP_ANALYTICS"
    CUSTOMER_INTELLIGENCE = "CUSTOMER_INTELLIGENCE"
    UNSUPPORTED           = "UNSUPPORTED"


@dataclass
class IntentResult:
    intent: IntentCategory
    confidence: float
    is_analytical: bool
    reasoning: str
    suggested_response: Optional[str] = None


# ── Deterministic rule tables ─────────────────────────────────────────────

_GREETING_EXACT = {
    "hi", "hello", "hey", "yo", "sup", "greetings",
    "good morning", "good afternoon", "good evening", "good night",
    "how are you", "how are you doing", "how do you do", "what's up",
    "whats up", "howdy",
}

_THANKS_EXACT = {
    "thanks", "thank you", "thank you so much", "cheers", "ty", "thx",
    "great thanks", "nice", "ok", "okay", "cool", "got it", "understood",
    "perfect", "awesome", "excellent", "great", "good", "noted",
}

_HELP_PATTERNS = [
    r"\bwhat can you do\b",
    r"\bwhat (are|r) (you|u) (capable of|able to do)\b",
    r"\bwho are you\b",
    r"\bhelp\b",
    r"\bhow (do|can) (i|you)\b.*\b(use|ask|query|analyze)\b",
    r"\bwhat (is|are) (your|the) (capabilities|features|functions)\b",
    r"\btell me about yourself\b",
    r"\bwhat do you (do|know)\b",
]

_UNSUPPORTED_PATTERNS = [
    r"\bweather\b", r"\bstock( price)?\b", r"\bsports?\b", r"\brecipe\b",
    r"\bcook\b", r"\bnews\b", r"\bfilm\b", r"\bmovie\b", r"\bmusic\b",
    r"\btomorrow'?s?\b.*\b(weather|forecast)\b",
    r"\bwhat is the capital\b", r"\bwho (is|was) (the )?(president|prime minister)\b",
    r"\bsolve\b.*\bmath\b", r"\btranslate\b",
]

_FORECAST_PATTERNS = [
    r"\bforecast\b", r"\bpredict\b", r"\bprojection\b", r"\bnext (month|quarter|year|week)\b",
    r"\bfuture\b.*\btrend\b", r"\btrend (over|for)\b",
]

_ANOMALY_PATTERNS = [
    r"\banomal(y|ies)\b", r"\boutlier\b", r"\bdetect\b.*\b(issue|problem|error)\b",
    r"\bunusual\b", r"\bsuspicious\b",
]

_VISUALIZATION_PATTERNS = [
    r"\bshow (as|me|a) (chart|graph|plot|bar|line|pie)\b",
    r"\bvisuali[sz]e\b", r"\bplot\b.*\bdata\b", r"\bbar chart\b",
    r"\bline chart\b", r"\bpie chart\b", r"\bcreate.*(chart|graph)\b",
    r"\bdraw\b.*\b(chart|graph|plot)\b",
]

_LOOKUP_PATTERNS = [
    r"\bhow many (records?|rows?|entries)\b",
    r"\btotal (records?|count|rows?)\b",
    r"\brow count\b", r"\bdataset size\b", r"\bcolumns?\b",
    r"\bschema\b", r"\bfields?\b",
    r"\blist (all |the )?(departments?|regions?|business units?|columns?)\b",
    r"\bwhat (are|is) the (departments?|regions?|columns?|fields?)\b",
    r"\bshow (all|the) (departments?|regions?|records?)\b",
]

# Broad analytics keywords derived from actual 37-column schema
_ANALYTICS_KEYWORDS = [
    "department", "business unit", "business_unit", "region",
    "revenue", "revenue impact", "revenue_impact",
    "cost savings", "cost_savings", "transaction amount",
    "kpi", "metric", "target", "deviation",
    "processing time", "processing_time",
    "risk", "risk level", "risk_level",
    "priority", "priority level",
    "escalation",
    "decision", "decision outcome",
    "sla", "sla breached",
    "confidence", "confidence score",
    "data quality", "quality score",
    "anomaly", "anomaly score",
    "tokens", "input tokens", "output tokens",
    "agents", "num agents", "query complexity",
    "human review", "requires_human_review",
    "accuracy", "feedback",
    "customer segment",
    "compare", "comparison", "vs", "versus",
    "average", "avg", "mean", "median",
    "highest", "lowest", "maximum", "minimum", "max", "min",
    "top", "bottom", "ranking", "rank",
    "trend", "over time", "by month", "by year", "by quarter",
    "distribution", "breakdown", "split",
    "percentage", "percent",
    "correlation", "relationship",
    "which", "what is the", "how many",
    "show me", "give me",
    "finance", "hr", "operations", "sales", "marketing", "it", "legal",
    "north", "south", "east", "west",
]

_FOLLOW_UP_PATTERNS = [
    r"\bits\b", r"\btheir\b", r"\bthose\b", r"\bsame\b",
    r"\bmore details?\b", r"\btell me more\b", r"\bexpand\b",
    r"\bbreak (it|that) down\b", r"\bcan you (also|further)\b",
    r"\bfor that\b", r"\bfor the (same|above)\b",
]

# ── Conversational response templates ────────────────────────────────────

_GREETING_RESPONSES = [
    "Hi! I'm your Enterprise AI Analyst. You can ask me questions about the connected enterprise dataset — such as department performance, revenue impact, anomalies, processing time, risk levels, KPIs, or human-review cases. What would you like to explore?",
    "Hello! I'm your Enterprise AI Data Analyst. How can I help you analyze the enterprise dataset today?",
    "Hey! I'm ready to help you analyze the enterprise dataset. Ask me about departments, regions, risk levels, revenue, anomalies, and more!",
]

_CASUAL_RESPONSES = {
    "thanks": "You're welcome! Feel free to ask another question about the dataset.",
    "thank you": "Happy to help! Let me know if you'd like to explore more insights.",
    "okay": "Got it! What else would you like to analyze?",
    "ok": "Got it! What else would you like to analyze?",
    "cool": "Great! Ask me anything about the enterprise data.",
    "nice": "Glad that was helpful! What else can I help with?",
    "perfect": "Great! Is there anything else you'd like to explore in the dataset?",
    "noted": "Understood. Anything else you'd like me to analyze?",
    "great": "Wonderful! Feel free to ask about any aspect of the enterprise data.",
    "awesome": "Happy to help! What would you like to explore next?",
    "excellent": "Glad it was useful! Any other data questions?",
    "good": "Glad to hear it! Anything else I can help analyze?",
}

_HELP_RESPONSE = (
    "I can analyze the connected enterprise dataset in the following ways:\n\n"
    "• **Revenue Analysis** — revenue impact, cost savings, transaction amounts by department, region, or business unit\n"
    "• **Risk Analysis** — risk levels, escalation counts, decision outcomes\n"
    "• **Performance Metrics** — processing time, KPI current vs. target values, deviation percentages\n"
    "• **Anomaly Detection** — anomalies by department, region, or agent\n"
    "• **SLA & Review** — SLA breach rates, human-review requirements\n"
    "• **Charts & Visualizations** — bar charts, comparisons, distributions\n"
    "• **Forecasts** — trend analysis and projections where data allows\n\n"
    "Just ask a question about the data — for example: *'Which department has the highest revenue impact?'*"
)

_UNSUPPORTED_RESPONSE = (
    "I'm specialized for enterprise dataset analysis only. That question is outside the scope of the connected dataset. "
    "Try asking about departments, regions, risk levels, revenue, anomalies, KPIs, or processing times."
)

_GENERIC_GREETING_RESPONSE = _GREETING_RESPONSES[0]


class IntentRouter:
    """
    Lightweight intent classifier.

    Fast-path first (deterministic) → keyword scan → conservative fallback.
    No LLM calls needed for obvious conversational inputs.
    """

    def classify(self, message: str) -> IntentResult:
        normalized = message.strip().lower()
        normalized = re.sub(r"[!?.,'\"]+$", "", normalized).strip()

        # ── 1. Deterministic greeting / thanks ───────────────────────────
        if normalized in _GREETING_EXACT:
            return IntentResult(
                intent=IntentCategory.GREETING,
                confidence=1.0,
                is_analytical=False,
                reasoning="Exact match in greeting table.",
                suggested_response=_GENERIC_GREETING_RESPONSE,
            )

        if normalized in _THANKS_EXACT:
            suggested = _CASUAL_RESPONSES.get(normalized, "You're welcome! Ask me anything about the dataset.")
            return IntentResult(
                intent=IntentCategory.CASUAL_CONVERSATION,
                confidence=1.0,
                is_analytical=False,
                reasoning="Exact match in casual/thanks table.",
                suggested_response=suggested,
            )

        # ── 2. Help / capability questions ───────────────────────────────
        for pattern in _HELP_PATTERNS:
            if re.search(pattern, normalized):
                return IntentResult(
                    intent=IntentCategory.HELP,
                    confidence=0.97,
                    is_analytical=False,
                    reasoning=f"Matched help pattern: {pattern}",
                    suggested_response=_HELP_RESPONSE,
                )

        # ── 3. Out-of-scope topics ────────────────────────────────────────
        for pattern in _UNSUPPORTED_PATTERNS:
            if re.search(pattern, normalized):
                return IntentResult(
                    intent=IntentCategory.UNSUPPORTED,
                    confidence=0.95,
                    is_analytical=False,
                    reasoning=f"Matched unsupported-topic pattern: {pattern}",
                    suggested_response=_UNSUPPORTED_RESPONSE,
                )

        # ── 3.5. Customer Intelligence intent detection ─────────────────
        ci_patterns = [
            r"\blaptop\b", r"\blaptops\b", r"\bcustomer journey\b", r"\bcustomer\b.*\bdo\b",
            r"\bviews?\b", r"\bcart\b", r"\bcheckout\b", r"\bconversion\b", r"\bleaving\b",
            r"\bdrop-off\b", r"\bdrop off\b", r"\bproduct views?\b", r"\bmost views\b",
            r"\bsells the most\b", r"\bhigh views\b", r"\blow purchases\b", r"\barun\b",
        ]
        for pattern in ci_patterns:
            if re.search(pattern, normalized):
                return IntentResult(
                    intent=IntentCategory.CUSTOMER_INTELLIGENCE,
                    confidence=0.96,
                    is_analytical=True,
                    reasoning=f"Matched Customer Intelligence pattern: {pattern}",
                )

        # ── 4. Forecast request ───────────────────────────────────────────
        for pattern in _FORECAST_PATTERNS:
            if re.search(pattern, normalized):
                return IntentResult(
                    intent=IntentCategory.FORECAST_REQUEST,
                    confidence=0.93,
                    is_analytical=True,
                    reasoning=f"Matched forecast pattern: {pattern}",
                )

        # ── 5. Anomaly request ────────────────────────────────────────────
        for pattern in _ANOMALY_PATTERNS:
            if re.search(pattern, normalized):
                return IntentResult(
                    intent=IntentCategory.ANOMALY_ANALYSIS,
                    confidence=0.93,
                    is_analytical=True,
                    reasoning=f"Matched anomaly pattern: {pattern}",
                )

        # ── 6. Visualization request ──────────────────────────────────────
        for pattern in _VISUALIZATION_PATTERNS:
            if re.search(pattern, normalized):
                return IntentResult(
                    intent=IntentCategory.VISUALIZATION_REQUEST,
                    confidence=0.92,
                    is_analytical=True,
                    reasoning=f"Matched visualization pattern: {pattern}",
                )

        # ── 7. Simple dataset lookup (count/schema) ───────────────────────
        for pattern in _LOOKUP_PATTERNS:
            if re.search(pattern, normalized):
                return IntentResult(
                    intent=IntentCategory.DATASET_LOOKUP,
                    confidence=0.90,
                    is_analytical=True,
                    reasoning=f"Matched lookup pattern: {pattern}",
                )

        # ── 8. Analytical keyword scan ────────────────────────────────────
        for kw in _ANALYTICS_KEYWORDS:
            if kw in normalized:
                return IntentResult(
                    intent=IntentCategory.DATASET_ANALYTICS,
                    confidence=0.85,
                    is_analytical=True,
                    reasoning=f"Matched analytics keyword: '{kw}'",
                )

        # ── 9. Follow-up / contextual messages ────────────────────────────
        # Short messages with follow-up words may be contextual
        if len(normalized.split()) <= 8:
            for pattern in _FOLLOW_UP_PATTERNS:
                if re.search(pattern, normalized):
                    return IntentResult(
                        intent=IntentCategory.FOLLOW_UP_ANALYTICS,
                        confidence=0.75,
                        is_analytical=True,
                        reasoning=f"Short follow-up message matched pattern: {pattern}",
                    )

        # ── 10. Very short unrecognized message → casual ──────────────────
        word_count = len(normalized.split())
        if word_count <= 3:
            return IntentResult(
                intent=IntentCategory.CASUAL_CONVERSATION,
                confidence=0.70,
                is_analytical=False,
                reasoning="Very short message with no analytical keywords.",
                suggested_response="I'm here! Feel free to ask any question about the enterprise dataset.",
            )

        # ── 11. Conservative fallback → treat as analytics ────────────────
        return IntentResult(
            intent=IntentCategory.DATASET_ANALYTICS,
            confidence=0.65,
            is_analytical=True,
            reasoning="No specific pattern matched; defaulting to analytics pipeline.",
        )


# Module-level singleton
_router_instance: Optional[IntentRouter] = None


def get_intent_router() -> IntentRouter:
    global _router_instance
    if _router_instance is None:
        _router_instance = IntentRouter()
    return _router_instance
