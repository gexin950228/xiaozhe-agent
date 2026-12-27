"""新机器一次性环境引导。

在另一台 Windows 电脑上 clone/pull 本仓库后，在本目录执行：
    python scripts/bootstrap_new_machine.py

它会：
1. 用 uv 按 agent-course-versions/uv.lock 重建 .venv（已存在则跳过）
2. git config core.hooksPath scripts/githooks   ← pull 后自动同步编辑器配置
3. 运行 sync_extra_paths.py 生成本机专属配置（绝对路径按本机用户名生成）
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COURSE_DIR = ROOT / "agent-course-versions"
VENV_PY = COURSE_DIR / ".venv" / "Scripts" / "python.exe"


def run(cmd: list[str], **kwargs: object) -> None:
    print("+", " ".join(cmd))
    subprocess.run(cmd, check=True, **kwargs)


def main() -> int:
    # 1) venv：已有则跳过（uv sync 幂等，也可重复执行更新依赖）
    if not VENV_PY.exists():
        run(["uv", "sync"], cwd=COURSE_DIR)
    else:
        print(f"venv 已存在: {VENV_PY}")
        run(["uv", "sync"], cwd=COURSE_DIR)

    # 2) 启用 git 钩子（core.hooksPath 是本机配置，每台机器执行一次）
    run(["git", "config", "core.hooksPath", "scripts/githooks"], cwd=ROOT)

    # 3) 生成本机编辑器配置（绝对路径按当前机器生成）
    run([str(VENV_PY), str(ROOT / "scripts" / "sync_extra_paths.py")], cwd=ROOT)

    print("\n完成。请在编辑器中：文件 → 打开工作区从文件 → xiaozhe-agent.code-workspace")
    print("并把 Python 解释器选择为 agent-course-versions/.venv/Scripts/python.exe")
    return 0


if __name__ == "__main__":
    sys.exit(main())
