import hashlib
import json
from typing import Dict, Any

class MLAValidator:
    """
    Validates that different language versions of a song are compatible for MLA.
    Constraints:
    1. Identical structure (segment counts).
    2. BPM within tolerance.
    3. Chorus onsets within tolerance (±250ms).
    """
    
    def __init__(self, bpm_tolerance: float = 1.0, onset_tolerance_ms: int = 250):
        self.bpm_tolerance = bpm_tolerance
        self.onset_tolerance_ms = onset_tolerance_ms

    def validate(self, primary_analysis: Dict[str, Any], alternate_analysis: Dict[str, Any]) -> Dict[str, Any]:
        results = {
            "valid": True,
            "errors": [],
            "drift_ms": 0
        }

        # 1. BPM Check
        p_bpm = primary_analysis.get("bpm", 0)
        a_bpm = alternate_analysis.get("bpm", 0)
        if abs(p_bpm - a_bpm) > self.bpm_tolerance:
            results["valid"] = False
            results["errors"].append(f"BPM mismatch: {p_bpm} vs {a_bpm}")

        # 2. Structure Check
        p_segments = primary_analysis.get("segments", [])
        a_segments = alternate_analysis.get("segments", [])
        if len(p_segments) != len(a_segments):
            results["valid"] = False
            results["errors"].append(f"Structure mismatch: {len(p_segments)} segments vs {len(a_segments)}")

        # 3. Chorus Onset Drift
        p_choruses = [s for s in p_segments if s.get("label") == "chorus"]
        a_choruses = [s for s in a_segments if s.get("label") == "chorus"]
        
        if len(p_choruses) != len(a_choruses):
            results["valid"] = False
            results["errors"].append("Chorus count mismatch")
        else:
            max_drift = 0
            for i in range(len(p_choruses)):
                drift = abs(p_choruses[i]["start_ms"] - a_choruses[i]["start_ms"])
                max_drift = max(max_drift, drift)
                if drift > self.onset_tolerance_ms:
                    results["valid"] = False
                    results["errors"].append(f"Chorus {i+1} drift too high: {drift}ms")
            results["drift_ms"] = max_drift

        return results
