
import json
import ollama
import re


MODEL_NAME = "qwen2.5:3b"



def extract_deadlines(document_text):

    date_pattern = (
        r"\b\d{1,2}(?:st|nd|rd|th)?\s+"
        r"(?:January|February|March|April|May|June|July|August|"
        r"September|October|November|December|"
        r"Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)"
        r"\s+\d{4}\b"
        r"|\b\d{4}-\d{2}-\d{2}\b"
        r"|\b\d{1,2}[/.-]\d{1,2}[/.-]\d{4}\b"
    )

    deadlines = []

    for line in document_text.splitlines():

        # Ignore document issue-date lines
        if re.search(
            r"^\s*(date|issue date|dated)\s*:",
            line,
            re.IGNORECASE
        ):
            continue

        # Only consider dates mentioned with deadline wording
        if not re.search(
            r"\b(by|before|deadline|due|on or before|"
            r"no later than|reach by)\b",
            line,
            re.IGNORECASE
        ):
            continue

        matches = re.findall(
            date_pattern,
            line,
            re.IGNORECASE
        )

        deadlines.extend(matches)

    return list(dict.fromkeys(deadlines))


def normalize_required_actions(actions, deadlines):

    if not isinstance(actions, list):
        return []

    cleaned_actions = [
        str(action).strip()
        for action in actions
        if action and str(action).strip()
    ]

    if not deadlines:
        return cleaned_actions

    for deadline in deadlines:

        deadline_action = None
        main_action_index = None

        for index, action in enumerate(cleaned_actions):

            if deadline.lower() not in action.lower():
                continue

            # Find a separate sentence describing when
            # the same report must reach the department.
            if re.search(
                r"\b(reach|received|arrive)\b",
                action,
                re.IGNORECASE
            ):
                deadline_action = index
                break

        if deadline_action is None:
            continue

        for index, action in enumerate(cleaned_actions):

            if index == deadline_action:
                continue

            if re.search(
                r"\b(prepare|compile|submit)\b",
                action,
                re.IGNORECASE
            ):
                main_action_index = index
                break

        if main_action_index is not None:

            main_action = cleaned_actions[main_action_index].rstrip(" .")

            if deadline.lower() not in main_action.lower():
                cleaned_actions[main_action_index] = (
                    f"{main_action} by {deadline}."
                )

            cleaned_actions.pop(deadline_action)

    return cleaned_actions


def extract_responsible_authority(document_text):

    pattern = (
        r"^\s*([A-Z][A-Za-z\s&,-]+?)"
        r"\s+(?:shall|must)\b"
    )

    matches = re.findall(
        pattern,
        document_text,
        re.IGNORECASE | re.MULTILINE
    )

    return list(dict.fromkeys(
        match.strip() for match in matches
    ))


def extract_information_with_ai(document_text):

    if not document_text or not document_text.strip():
        raise ValueError("Document text is empty.")

    prompt = f"""
You are an expert assistant for extracting structured information
from Indian Government Orders, Circulars and Notifications.

Read the complete document carefully and extract:

1. document_title
2. department
3. order_number
4. issuing_authority
5. issue_date
6. required_actions
7. responsible_authority
8. deadline
9. district_applicability

TITLE RULES:

- Prefer the actual Subject: or Sub: line as document_title.
- Remove the Subject: or Sub: prefix.
- Do not use disclaimers or introductory notices as titles.
- Return null if no reliable title exists.

REQUIRED ACTION RULES:

- Extract every distinct actionable instruction.
- Combine sentences describing the same activity.
- A deadline is a condition of an action, not a separate action.
- Include deadlines in their related actions.
- Retaining a copy or maintaining records is a separate action.
- Do not omit any actionable instruction.
- Return each action as a complete string.
- Return an empty array if no actionable instruction exists.

RESPONSIBILITY RULES:

- Identify the authority performing each action.
- Do not confuse issuing and responsible authorities.
- Use only information supported by the document.
- Return an empty array if unavailable.

DEADLINE RULES:

- Extract explicitly mentioned deadlines.
- Do not use issue dates as deadlines.
- Return an empty array if no deadline exists.

DISTRICT APPLICABILITY RULES:

- Return "ALL_DISTRICTS" only when the document
  explicitly establishes applicability to all districts.
- Return specific district names when identified.
- Return null when applicability cannot be established.
- Do not assume all districts are covered merely because
  a district-level officer is mentioned.

GENERAL RULES:

- Never invent missing information.
- Return null for unavailable single-value fields.
- Return empty arrays for unavailable list fields.
- Preserve the full department name.
- Return valid JSON only.

Use this exact JSON structure:

{{
    "document_title": null,
    "department": null,
    "order_number": null,
    "issuing_authority": null,
    "issue_date": null,
    "required_actions": [],
    "responsible_authority": [],
    "deadline": [],
    "district_applicability": null
}}

DOCUMENT TEXT:

{document_text}
"""

    response = ollama.chat(
        model=MODEL_NAME,
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        format="json"
    )

    ai_response = response["message"]["content"]

    try:
        extracted_data = json.loads(ai_response)
    except json.JSONDecodeError as error:
        raise ValueError("AI returned invalid JSON.") from error

    if not isinstance(extracted_data, dict):
        raise ValueError("AI returned an invalid data structure.")

    # Correct document title using the original text
    subject_match = re.search(
        r"^\s*(?:subject|sub)\s*:\s*(.+?)\s*$",
        document_text,
        re.IGNORECASE | re.MULTILINE
    )

    if subject_match:
        extracted_data["document_title"] = (
            subject_match.group(1).strip()
        )

    # Correct deadlines using the original document text
    deadlines = extract_deadlines(document_text)

    if deadlines:
        extracted_data["deadline"] = deadlines

    # Combine separate deadline sentences with related actions
    extracted_data["required_actions"] = normalize_required_actions(
        extracted_data.get("required_actions", []),
        extracted_data.get("deadline", [])
    )

    # Recover responsible authority from explicit document wording
    if not extracted_data.get("responsible_authority"):
        authorities = extract_responsible_authority(document_text)

        if authorities:
            extracted_data["responsible_authority"] = authorities

    return extracted_data
