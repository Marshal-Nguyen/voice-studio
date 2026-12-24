import subprocess
from types import SimpleNamespace

import pytest
from mimvox_engine.training import resume

NOT_FOUND_CP866 = "Информация: задачи, отвечающие заданным критериям, отсутствуют.\r\n".encode("cp866")


@pytest.mark.parametrize(
    ("stdout", "applio"),
    [
        (NOT_FOUND_CP866, False),
        (None, False),
        (b'"python.exe","4242","Console","1","2,048,000 K"\r\n', True),
    ],
)
def test_a_localized_tasklist_answer_is_read_as_bytes(monkeypatch, stdout, applio):
    monkeypatch.setattr(resume, "sys", SimpleNamespace(platform="win32"))
    monkeypatch.setattr(subprocess, "CREATE_NO_WINDOW", 0, raising=False)
    seen = {}

    def run(args, **kwargs):
        seen.update(kwargs)
        return subprocess.CompletedProcess(args, 0, stdout=stdout)

    monkeypatch.setattr(resume.subprocess, "run", run)
    assert resume._pid_is_applio(4242) is applio
    assert "text" not in seen and "encoding" not in seen


def test_saved_features_are_found_after_the_data_folder_moved(tmp_path):
    logdir = tmp_path / "new" / "runtime" / "applio" / "logs" / "mimvox_v"
    logdir.mkdir(parents=True)
    old = tmp_path / "old" / "runtime" / "applio" / "logs"
    rows = [
        f"{old}/mimvox_v/sliced_audios/0_0.wav|{old}/mimvox_v/extracted/0_0.npy|0",
        f"{old}/mute/sliced_audios/mute40000.wav|{old}/mute/extracted/mute.npy|0",
    ]
    (logdir / "filelist.txt").write_text("\n".join(rows) + "\n", encoding="utf-8")
    resume.relocate(logdir)
    logs = logdir.parent
    assert (logdir / "filelist.txt").read_text(encoding="utf-8").splitlines() == [
        f"{logs / 'mimvox_v' / 'sliced_audios' / '0_0.wav'}|{logs / 'mimvox_v' / 'extracted' / '0_0.npy'}|0",
        f"{logs / 'mute' / 'sliced_audios' / 'mute40000.wav'}|{logs / 'mute' / 'extracted' / 'mute.npy'}|0",
    ]
