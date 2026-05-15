from __future__ import annotations


REQUIRED_FRONT = [
    "Half-title",
    "Title page",
    "Copyright page",
    "Dedication",
    "Epigraph",
    "Table of Contents",
    "Foreword",
    "Preface",
    "Acknowledgments",
    "Introduction",
]

REQUIRED_BACK = ["Afterword", "Appendix", "Glossary", "References", "About the author", "Back-cover copy"]


def score_structure(manuscript: dict) -> dict:
    front_titles = [item[0] for item in manuscript.get("front_matter", [])] + ["Table of Contents"]
    back_titles = [item[0] for item in manuscript.get("back_matter", [])]
    missing = [item for item in REQUIRED_FRONT if item not in front_titles] + [item for item in REQUIRED_BACK if item not in back_titles]
    expected_chapters = manuscript.get("brief", {}).get("chapters", 0)
    actual_chapters = len(manuscript.get("chapters", []))
    complete = not missing and expected_chapters == actual_chapters
    return {"score": 1.0 if complete else 0.5, "missing": missing, "expected_chapters": expected_chapters, "actual_chapters": actual_chapters}

