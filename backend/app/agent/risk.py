def calculate_risk(files):
    """
    Calculate a basic risk score for the changed files.
    """

    score = 0
    reasons = []

    for file in files:

        filename = file["filename"].lower()

        additions = file.get("additions", 0)
        deletions = file.get("deletions", 0)

        # Large changes are generally harder to review
        if additions + deletions > 100:
            score += 2
            reasons.append(
                f"Large change in {file['filename']}"
            )

        # Authentication/security related code
        if any(word in filename for word in [
            "auth",
            "login",
            "security",
            "permission"
        ]):
            score += 3
            reasons.append(
                f"Security-sensitive file: {file['filename']}"
            )

        # Database related changes
        if any(word in filename for word in [
            "database",
            "db",
            "migration",
            "schema"
        ]):
            score += 3
            reasons.append(
                f"Database-related file: {file['filename']}"
            )

        # Payment related code
        if any(word in filename for word in [
            "payment",
            "billing",
            "checkout"
        ]):
            score += 3
            reasons.append(
                f"Payment-related file: {file['filename']}"
            )

        # CI/CD changes
        if (
            filename.startswith(".github/")
            or "dockerfile" in filename
            or "docker-compose" in filename
        ):
            score += 2
            reasons.append(
                f"Infrastructure/CI change: {file['filename']}"
            )

    if score >= 7:
        level = "HIGH"
    elif score >= 3:
        level = "MEDIUM"
    else:
        level = "LOW"

    return {
        "score": score,
        "level": level,
        "reasons": reasons
    }

def build_verdict(risk, issues):
    """One merge recommendation from risk score + finding severities.

    Mirror of frontend verdictFor() in review-result.js — keep in sync.
    """
    counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    for issue in issues or []:
        severity = str(
            issue.get("severity", "low") if isinstance(issue, dict)
            else getattr(issue, "severity", "low")
        ).lower()
        if "critical" in severity:
            counts["critical"] += 1
        elif "high" in severity:
            counts["high"] += 1
        elif "medium" in severity or "moderate" in severity:
            counts["medium"] += 1
        else:
            counts["low"] += 1

    level = str((risk or {}).get("level", "LOW")).upper()
    blockers = counts["critical"] + counts["high"]
    if blockers:
        key, label = "do_not_merge", "Do not merge yet"
        why = f"{blockers} critical/high finding(s) must be fixed first."
    elif counts["medium"] or level == "HIGH":
        key, label = "request_changes", "Request changes"
        why = (f"{counts['medium']} medium finding(s) to fix or accept explicitly."
               if counts["medium"] else
               "Change touches high-risk areas (auth, database, payments or CI).")
    elif counts["low"] or level == "MEDIUM":
        key, label = "merge_with_comments", "Merge with comments"
        why = "Only minor findings. Safe to merge; address comments when convenient."
    else:
        key, label = "ready", "Ready to merge"
        why = "No findings and low change risk. Still run your normal tests and CI."
    return {"key": key, "label": label, "why": why, "counts": counts}
