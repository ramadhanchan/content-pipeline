import pytest

from content_pipeline.context import ContextSectionError, Section, render_context

STATE = {
    "brief": "Topik X",
    "research_notes": "Catatan riset.",
    "claims": [
        {"text": "harga fitur X", "status": "bertentangan", "note": "tidak ada di brief"}
    ],
    "angle": "Angle A",
    "outline": [{"label": "hook", "purpose": "menahan", "seconds": 3}],
    "gate1": {"feedback": ["lebih spesifik"]},
    "script": [{"beat": "hook", "vo": "Narasi.", "on_screen": "Buka"}],
    "hooks": ["Hook A", "Hook B", "Hook C"],
    "cover": {"prompt": "Meja rapi.", "overlay_text": "Rapat tanpa catatan"},
    "seo": {"title": "Judul", "caption": "Caption.", "hashtags": ["#a", "#b"]},
    "qa": {
        "blocking_issues": [
            {"stage": "script", "message": "Klaim harga tidak didukung."}
        ]
    },
}


@pytest.mark.parametrize(
    ("section", "expected"),
    [
        (Section.BRIEF, "Brief:\nTopik X"),
        (Section.RESEARCH, "Catatan riset:\nCatatan riset."),
        (Section.CLAIMS, "Klaim:\n- [bertentangan] harga fitur X (tidak ada di brief)"),
        (
            Section.RESEARCH_CLAIMS,
            "Klaim dari riset:\n- [bertentangan] harga fitur X (tidak ada di brief)",
        ),
        (Section.ANGLE, "Angle:\nAngle A"),
        (Section.BEATS, "- Label: hook | Durasi: 3s | Tujuan: menahan"),
        (Section.SCRIPT, "Script:\n- hook: Narasi. (teks layar: Buka)"),
        (Section.HOOKS, "Hook:\n- Hook A"),
        (Section.SELECTED_HOOK, "Hook terpilih:\nHook A"),
        (Section.COVER, "Cover:\nPrompt: Meja rapi.\nOverlay: Rapat tanpa catatan"),
        (Section.SEO, "SEO:\nJudul: Judul\nCaption: Caption.\nHashtag: #a #b"),
        (Section.OUTLINE_FEEDBACK, "Catatan perbaikan:\n- lebih spesifik"),
        (Section.QA_FINDINGS, "Temuan QA yang wajib diperbaiki:"),
        (
            Section.BLOCKING_ISSUES,
            "Masalah blocking deterministik yang sudah ditemukan kode:",
        ),
    ],
)
def test_section_renders_its_label(section, expected):
    assert expected in render_context(STATE, (section,))


def test_render_context_joins_sections_in_order():
    text = render_context(STATE, (Section.ANGLE, Section.SCRIPT))

    assert text == "Angle:\nAngle A\n\nScript:\n- hook: Narasi. (teks layar: Buka)"


def test_empty_sections_are_skipped():
    text = render_context(
        {"brief": "Topik"},
        (Section.RESEARCH, Section.CLAIMS, Section.OUTLINE_FEEDBACK),
    )

    assert text == ""


def test_empty_state_renders_nothing():
    assert render_context({}, tuple(Section)) == ""


def test_unknown_section_is_rejected():
    with pytest.raises(ContextSectionError):
        render_context(STATE, ["angel"])


def test_selected_hook_uses_only_the_first_hook():
    assert render_context(STATE, (Section.SELECTED_HOOK,)) == "Hook terpilih:\nHook A"


def test_qa_findings_and_blocking_issues_share_data_but_not_label():
    findings = render_context(STATE, (Section.QA_FINDINGS,))
    blocking = render_context(STATE, (Section.BLOCKING_ISSUES,))

    assert "Klaim harga tidak didukung." in findings
    assert "Klaim harga tidak didukung." in blocking
    assert findings != blocking
