import os
import re
import time
from typing import Dict, Any, Tuple

# Check for typesafe-sdk
try:
    from typesafe_sdk import TypeSafeClient, Score, Choice
    HAS_TYPESAFE = True
except ImportError:
    HAS_TYPESAFE = False

class TensionClassifier:
    def __init__(self):
        self.api_key = os.environ.get("TYPESAFE_API_KEY")
        self.use_jev = bool(HAS_TYPESAFE and self.api_key)
        self.client = None
        if self.use_jev:
            try:
                self.client = TypeSafeClient()
            except Exception as e:
                print(f"[Sentiment] Warning: Could not initialize TypeSafeClient: {e}")
                self.use_jev = False

        self.current_tension = 0.1
        self.ema_alpha = 0.25  # Smoothing factor

        # Regex patterns for deterministic fast-path
        self.error_pattern = re.compile(
            r"(error|fail|exception|traceback|panic|syntaxerror|typeerror|fatal|cannot find|timed out|abort)",
            re.IGNORECASE
        )
        self.success_pattern = re.compile(
            r"(success|passed|passed!|ok|completed|all tests pass|verified|fixed|clean)",
            re.IGNORECASE
        )
        self.review_pattern = re.compile(r"(/review|reviewing|code review|pr review)", re.IGNORECASE)

    def analyze_event(self, text: str, is_tool_error: bool = False, is_tool_success: bool = False) -> Tuple[float, str]:
        """
        Calculates instantaneous tension and state category.
        Returns: (tension: float 0.0-1.0, state: str)
        """
        raw_tension = self.current_tension
        state = "progress"

        if is_tool_error:
            raw_tension = min(1.0, raw_tension + 0.45)
            state = "critical_error"
        elif is_tool_success:
            raw_tension = max(0.05, raw_tension - 0.25)
            state = "smooth_progress"
        elif self.review_pattern.search(text):
            state = "reviewing"
            raw_tension = 0.35
        elif self.error_pattern.search(text):
            error_count = len(self.error_pattern.findall(text))
            raw_tension = min(1.0, raw_tension + 0.15 * error_count)
            state = "debugging_struggle"
        elif self.success_pattern.search(text):
            raw_tension = max(0.05, raw_tension - 0.15)
            state = "smooth_progress"

        # If Jev model is active and text has meaningful length, run rubric scoring
        if self.use_jev and self.client and len(text.strip()) > 50:
            try:
                jev_res = self._call_jev(text)
                if jev_res is not None:
                    raw_tension = (raw_tension * 0.4) + (jev_res * 0.6)
            except Exception as e:
                # Silent fallback to heuristic
                pass

        # Apply exponential moving average for smooth musical transitions
        self.current_tension = (self.ema_alpha * raw_tension) + ((1.0 - self.ema_alpha) * self.current_tension)
        self.current_tension = max(0.0, min(1.0, self.current_tension))

        return self.current_tension, state

    def _call_jev(self, text: str) -> float:
        """Call TypeSafe Jev model for tension score"""
        response = self.client.system_one(
            state={"agent_output": text[:1000]},
            questions={
                "tension": Score(
                    instructions="Rate the tension, difficulty, or frustration level of this agent's coding progress (1 is idyllic/smooth, 5 is critical failure/stuck).",
                    levels=5
                )
            }
        )
        val = response.answers.tension.value
        # Normalize 1..5 to 0.0..1.0
        return (val - 1.0) / 4.0

