from kbgen.pipeline import run


def test_pipeline_rejects_incomplete_and_masks_pii():
    results = run("data/sample/tickets.csv")
    assert len(results) == 2                      # third ticket has no resolution
    assert all(r["status"] == "draft" for r in results)
    assert not any("jane.doe@example.com" in r["prompt"] for r in results)


def test_main_returns_usage_error_without_file(capsys):
    from kbgen.pipeline import main
    assert main([]) == 2 and "Usage" in capsys.readouterr().err


def test_main_reports_missing_and_unsupported_files(capsys, tmp_path):
    from kbgen.pipeline import main
    assert main([str(tmp_path / "missing.csv")]) == 1
    bad = tmp_path / "tickets.txt"
    bad.write_text("x", encoding="utf-8")
    assert main([str(bad)]) == 1
    assert "Unsupported file type" in capsys.readouterr().err


def test_main_prints_one_line_per_draft(capsys):
    from kbgen.pipeline import main
    assert main(["data/sample/tickets.csv"]) == 0
    assert capsys.readouterr().out.count(" draft") == 2
