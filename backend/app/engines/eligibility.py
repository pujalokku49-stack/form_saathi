def assess(profile: dict, scheme: dict) -> dict:
    requirements = []
    matched = 0
    not_matched = 0
    needs_verification = 0

    for requirement in scheme["eligibility"]:
        field = requirement["field"]
        rule_type = requirement["type"]
        value = profile.get(field)
        status = "NEEDS VERIFICATION"
        reason = "Provide this information or verify it against official records."

        if rule_type == "unknown":
            status = "NEEDS VERIFICATION"
            reason = "This criterion cannot be decided from the current profile."
        elif value is None or value == "":
            status = "NEEDS VERIFICATION"
            reason = f"Add {field.replace('_', ' ')} to complete this check."
        elif rule_type == "minimum":
            try:
                if int(value) >= int(requirement["value"]):
                    status = "MATCHED"
                    reason = f"Profile value {value} meets the minimum of {requirement['value']}."
                else:
                    status = "NOT MATCHED"
                    reason = f"Profile value {value} is below the minimum of {requirement['value']}."
            except (TypeError, ValueError):
                status = "NEEDS VERIFICATION"
                reason = f"Add a valid numeric value for {field.replace('_', ' ')}."
        elif rule_type == "maximum":
            try:
                if int(value) <= int(requirement["value"]):
                    status = "MATCHED"
                    reason = f"Profile value {value} is within the limit of {requirement['value']}."
                else:
                    status = "NOT MATCHED"
                    reason = f"Profile value {value} exceeds the limit of {requirement['value']}."
            except (TypeError, ValueError):
                status = "NEEDS VERIFICATION"
                reason = f"Add a valid numeric value for {field.replace('_', ' ')}."
        elif rule_type == "text":
            if str(value).lower() == str(requirement["value"]).lower():
                status = "MATCHED"
                reason = f"Profile value matches {requirement['value']}."
            else:
                status = "NOT MATCHED"
                reason = f"Profile value does not match {requirement['value']}."

        if status == "MATCHED":
            matched += 1
        elif status == "NOT MATCHED":
            not_matched += 1
        else:
            needs_verification += 1
        requirements.append({"id": requirement["id"], "label": requirement["label"], "status": status, "reason": reason})

    if matched == len(requirements) and not_matched == 0:
        score = 100
        next_action = "Proceed to document preparation and verify all official requirements."
    else:
        score = max(10, round(((matched + 0.5 * needs_verification) / max(len(requirements), 1)) * 100))
        next_action = "Complete your profile and verify information marked for review."

    return {
        "scheme_id": scheme["id"], "score": score, "requirements": requirements,
        "summary": {"matched": matched, "not_matched": not_matched, "needs_verification": needs_verification},
        "next_action": next_action,
        "disclaimer": "This is a readiness indication based on demonstration profile data. It is not a guarantee of eligibility or approval."
    }
