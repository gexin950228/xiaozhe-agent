"""同步课程工作区配置：extraPaths + 多根工作区 + 解释器绝对路径。

用法：python scripts/sync_extra_paths.py
git pull 后由 .git/hooks/post-merge 自动触发。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COURSE_DIR = ROOT / "agent-course-versions"
VENV_PY = COURSE_DIR / ".venv" / "Scripts" / "python.exe"


def discover_backends() -> list[Path]:
    """按课程序号排序返回所有 lesson-*/backend 目录。"""
    return sorted(p / "backend" for p in COURSE_DIR.glob("lesson-*") if (p / "backend").is_dir())


def sync() -> None:
    backends = discover_backends()

    # 1) .vscode/settings.json（单文件夹模式 fallback）
    settings_path = ROOT / ".vscode" / "settings.json"
    settings: dict = {}
    if settings_path.exists():
        settings = json.loads(settings_path.read_text(encoding="utf-8"))
    settings["python.analysis.extraPaths"] = [str(COURSE_DIR), *[str(b) for b in backends]]
    if VENV_PY.exists():
        settings["python.defaultInterpreterPath"] = str(VENV_PY)
    settings["python.languageServer"] = "Pylance"
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    settings_path.write_text(json.dumps(settings, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # 2) 多根工作区（每课 backend 独立根，同名包互不干扰；每根自带 extraPaths 双保险）
    folders: list[dict[str, object]] = [{"path": "."}]
    if (COURSE_DIR / "course_runtime").is_dir():
        folders.append({"name": "course_runtime", "path": "agent-course-versions/course_runtime"})
    for b in backends:
        folders.append({
            "name": f"{b.parent.name} backend",
            "path": b.relative_to(ROOT).as_posix(),
            "settings": {
                "python.analysis.extraPaths": [str(b), str(COURSE_DIR)],
            },
        })
    workspace = {
        "folders": folders,
        "settings": {
            "python.defaultInterpreterPath": str(VENV_PY) if VENV_PY.exists() else "",
            "python.analysis.extraPaths": [str(COURSE_DIR)],
        },
    }
    (ROOT / "xiaozhe-agent.code-workspace").write_text(
        json.dumps(workspace, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # 3) pyrightconfig.json：executionEnvironments 给每课精确的导入解析根。
    #    Pylance 与 pyright CLI 都原生支持，不依赖编辑器对文件夹设置的作用域行为。
    def rel(p: Path) -> str:
        return p.relative_to(ROOT).as_posix()

    envs: list[dict[str, object]] = []
    envs += [
        {"root": rel(b), "extraPaths": [rel(b), rel(COURSE_DIR)]}
        for b in backends
    ]
    pyright_config: dict[str, object] = {
        "include": [rel(COURSE_DIR)],
        "exclude": [rel(COURSE_DIR / ".venv"), "**/__pycache__"],
        "typeCheckingMode": "basic",
        "useLibraryCodeForTypes": True,
    }
    if VENV_PY.exists():
        pyright_config["venvPath"] = rel(COURSE_DIR)
        pyright_config["venv"] = ".venv"
    pyright_config["executionEnvironments"] = envs
    (ROOT / "pyrightconfig.json").write_text(
        json.dumps(pyright_config, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # 4) 每课 backend 放一份自己的 pyrightconfig（多根工作区模式下每个文件夹独立发现配置）
    #    注意：extraPaths 是“导入根”而非包目录——course_runtime 的父目录才是正确条目
    per_lesson = {
        "venvPath": str(COURSE_DIR),
        "venv": ".venv",
        "typeCheckingMode": "basic",
        "executionEnvironments": [
            {"root": ".", "extraPaths": [".", str(COURSE_DIR)]},
        ],
    }
    for b in backends:
        (b / "pyrightconfig.json").write_text(
            json.dumps(per_lesson, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    print(f"sync OK: {len(backends)} 个课程 backend 已同步（workspace + pyrightconfig）")


if __name__ == "__main__":
    sys.exit(sync() or 0)
