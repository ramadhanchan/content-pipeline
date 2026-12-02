from content_pipeline.workspace import PACKAGE_FILENAME, export_package
from tests.fakes import (
    cover_answer,
    hooks_answer,
    outline_answer,
    qa_answer,
    research_answer,
    script_answer,
    seo_answer,
)
from tests.helpers import package, resume, start

RESEARCH = [research_answer("Catatan riset.")]

BLOCKING = qa_answer(
    {
        "blocking_issues": [
            {"stage": "script", "message": "Klaim harga tidak didukung riset."}
        ]
    }
)


def approved(settings, **overrides):
    run, scripted, checkpointer = start(
        settings,
        research=RESEARCH,
        outline=[outline_answer()],
        **package(**overrides),
    )
    view = resume(settings, scripted, checkpointer, run.thread_id, "approve")
    return run, view


def retry_path(**overrides):
    scripts = {
        "script": [script_answer(), script_answer()],
        "hooks": [hooks_answer(), hooks_answer()],
        "cover": [cover_answer(), cover_answer()],
        "seo": [seo_answer(), seo_answer()],
    }
    scripts.update(overrides)
    return scripts


def package_path(settings, thread_id):
    return settings.workspace_root / thread_id / PACKAGE_FILENAME


def test_package_markdown_contains_every_artifact(settings):
    run, view = approved(settings)

    path = package_path(settings, run.thread_id)
    content = path.read_text(encoding="utf-8")

    assert view.status == "awaiting_publish"
    assert "# Transkrip rapat otomatis" in content
    assert "### 1. hook" in content
    assert "**Voice-over:** Narasi pembuka." in content
    assert "**Teks layar:** Buka" in content
    assert "1. Kenapa transkrip rapat masih manual?" in content
    assert "**Prompt visual:** Meja kerja rapi dengan laptop terbuka." in content
    assert "**Teks overlay:** Rapat tanpa catatan" in content
    assert "**Caption:** Coba alur ini untuk transkrip rapat." in content
    assert "**Hashtag:** #aitools #produktivitas" in content
    assert "## Catatan QA" not in content


def test_package_is_exported_when_the_episode_needs_revision(settings):
    run, view = approved(
        settings, **retry_path(qa=[BLOCKING, BLOCKING])
    )

    content = package_path(settings, run.thread_id).read_text(encoding="utf-8")

    assert view.status == "needs_revision"
    assert "## Catatan QA" in content
    assert "Klaim harga tidak didukung riset." in content


def test_package_uses_the_revised_beat(settings):
    run, _ = approved(
        settings,
        qa=[
            qa_answer(
                {
                    "revised_beats": [
                        {
                            "beat": "isi",
                            "vo": "Narasi isi yang lebih tenang.",
                            "on_screen": "Isi",
                        }
                    ]
                }
            )
        ],
    )

    content = package_path(settings, run.thread_id).read_text(encoding="utf-8")

    assert "Narasi isi yang lebih tenang." in content
    assert "Narasi isi." not in content


def test_export_is_idempotent(settings, tmp_path):
    _, view = approved(settings)
    directory = tmp_path / "export"

    first = export_package(view.state, directory)
    first_content = first.read_text(encoding="utf-8")
    second = export_package(view.state, directory)

    assert first == second
    assert list(directory.iterdir()) == [first]
    assert second.read_text(encoding="utf-8") == first_content


def test_package_lives_inside_the_thread_workspace(settings):
    run, _ = approved(settings)

    path = package_path(settings, run.thread_id)

    assert path.parent == settings.workspace_root / run.thread_id
    assert path.is_file()
