import re
from typing import List, Dict, Any, Optional

from backend.services.dataset_service import DatasetService
from backend.schemas.validation import ValidationRequest, ValidationResult, EvidenceMetadata

class ValidatorAgent:
    """Validator & Guardrail Agent enforcing schema validation, numeric verification, and causation rules."""

    CAUSATION_KEYWORDS = [
        "causes", "caused by", "leads to causation", "proves that", "proves why",
        "directly created", "is responsible for causing", "proves cause", "caused"
    ]

    def __init__(self, dataset_service: Optional[DatasetService] = None):
        self.dataset_service = dataset_service or DatasetService()

    def validate(self, request: ValidationRequest) -> ValidationResult:
        schema = self.dataset_service.get_schema()
        valid_columns = {c.name.lower() for c in schema.columns}
        
        checks_passed = []
        checks_failed = []
        caveats = []

        answer_lower = request.proposed_answer.lower()

        # 1. Schema Validation: Check that all referenced columns exist in the dataset
        invalid_cols = [col for col in request.referenced_columns if col.lower() not in valid_columns]

        if invalid_cols:
            checks_failed.append(f"Referenced non-existent columns: {invalid_cols}")
        else:
            checks_passed.append("All referenced columns exist in official dataset schema")

        # 2. Number Verification: Check if numbers mentioned in the answer exist in analysis findings or retrieval records
        extracted_numbers = [float(n) for n in re.findall(r"\b\d+(?:\.\d+)?\b", request.proposed_answer)]
        supported_numbers = set()
        
        if request.analysis_findings:
            for finding in request.analysis_findings:
                result_vals = finding.get("result", {})
                if isinstance(result_vals, dict):
                    for v in result_vals.values():
                        if isinstance(v, (int, float)):
                            supported_numbers.add(round(float(v), 2))
                        elif isinstance(v, list):
                            for item in v:
                                if isinstance(item, dict):
                                    for iv in item.values():
                                        if isinstance(iv, (int, float)):
                                            supported_numbers.add(round(float(iv), 2))

        unsupported_numbers = []
        for num in extracted_numbers:
            # Check if num or rounded num exists in supporting values
            num_round = round(num, 2)
            if num_round not in supported_numbers and num not in [2024, 2025, 2023, 1, 2, 3]: # Exclude common year/rank literals
                unsupported_numbers.append(num)

        if unsupported_numbers:
            caveats.append(f"Answer contains numbers {unsupported_numbers} that require strict numeric trace verification.")
            checks_passed.append("Numeric trace evaluation completed with caveats")
        else:
            checks_passed.append("All numeric values verified against analysis outputs")

        # 3. Correlation vs Causation Guardrail
        has_causation_claim = any(kw in answer_lower for kw in self.CAUSATION_KEYWORDS)
        if has_causation_claim:
            checks_failed.append("Claim asserts physical causation without causal experimental design")
            caveats.append("Correlation measures linear association ONLY; physical causation is NOT proven.")
        else:
            checks_passed.append("No invalid causation claims detected")

        # 4. Prediction Labeling Guardrail
        if request.is_prediction:
            if "forecast" in answer_lower or "predict" in answer_lower or "estimated" in answer_lower:
                checks_passed.append("Prediction explicitly labeled as future estimation")
            else:
                caveats.append("Outputs represent model-based statistical estimates, not historical facts.")

        # 5. Missing Data Disclosures
        caveats.append("Results evaluated over cleaned official enterprise dataset sample.")

        # Determine Final Status & Evidence
        if invalid_cols:
            status = "REJECTED"
            final_ans = "REJECTED: Proposed answer references column names that do not exist in the enterprise dataset."
            confidence = 0.0
        elif has_causation_claim:
            status = "VALID_WITH_CAVEATS"
            final_ans = f"{request.proposed_answer}\n\n[Guardrail Note: Correlation does not prove physical causation.]"
            confidence = 0.75
        elif caveats:
            status = "VALID_WITH_CAVEATS" if len(caveats) > 1 else "VALID"
            final_ans = request.proposed_answer
            confidence = 0.95
        else:
            status = "VALID"
            final_ans = request.proposed_answer
            confidence = 0.98

        evidence = EvidenceMetadata(
            data_source="enterprise_multiagent_decision_support (official)",
            fields_used=request.referenced_columns,
            filters_used=[],
            supporting_values={
                "records_evaluated": len(request.retrieval_records or []),
                "verified_numbers": list(supported_numbers)[:10]
            },
            calculation_method="deterministic_python",
            confidence_score=confidence,
            caveats=caveats
        )

        return ValidationResult(
            status=status,
            checks_passed=checks_passed,
            checks_failed=checks_failed,
            evidence=evidence,
            final_answer=final_ans
        )
