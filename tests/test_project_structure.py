from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_required_project_directories_exist():
    for name in ("data", "notebooks", "reports", "src", "tests", "logs"):
        assert (ROOT / name).is_dir()


def test_seven_pipeline_modules_exist():
    for name in (
        "acquisition.py", "exploration.py", "preprocessing.py",
        "segmentation.py", "features.py", "representation.py", "analysis.py",
    ):
        assert (ROOT / "src" / name).is_file()
