"""Affiliation wording submitted to USU for approval (design_document.md 7.7).

Branding tests remove exactly these sentences before checking that no other
University of Sydney name, abbreviation or claim appears.
"""

HOME_INTRO = (
    "Nonlinear Upper Limb Dynamics Laboratory is an armwrestling club at the "
    "University of Sydney, registered with the University of Sydney Union (USU). "
    "Based near Sydney’s CBD, the club welcomes people of all experience levels."
)
ABOUT_INTRO = (
    "Nonlinear Upper Limb Dynamics Laboratory is a student-led, community-focused "
    "armwrestling club registered with the University of Sydney Union (USU)."
)


def without_approved_affiliation(content: str) -> str:
    for sentence in (HOME_INTRO, ABOUT_INTRO):
        content = content.replace(sentence, "")
    return content
