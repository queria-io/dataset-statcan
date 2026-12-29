"""WDS の全表一覧を基準に、更新された統計表を表ごとに入れ替える。"""

import logging
import os
import subprocess
from pathlib import Path

from pipelines import statcan

logging.basicConfig(level=logging.INFO, format="%(message)s")
BATCH_SIZE = 200


def build(cubes: dict[str, dict], *, apply: bool = False) -> None:
    # ローカルは同じ DB に続けて書く。テスト失敗や中断があれば同じ入力を再実行する。
    marker = Path("target/statcan-pending")
    profile = [] if apply else ["--profiles-dir", "ci"]
    if not apply and marker.exists():
        subprocess.run(["dbt", "build", *profile], check=True)
        marker.unlink()
    todo = statcan.pending(cubes, statcan.versions())
    logging.info("WDS: %d tables, %d new or changed", len(cubes), len(todo))
    while todo:
        done = statcan.fetch_batch(Path("data"), cubes, todo[:BATCH_SIZE])
        if not apply:
            marker.write_text("\n".join(done))
        subprocess.run(["dbt", "build", *profile], check=True)
        if not apply:
            marker.unlink()
        del todo[:len(done)]
        logging.info("WDS: %d remaining", len(todo))
        if apply:
            # 共通の Apply がテスト済みのカタログを保存する。次の回はそこから続ける。
            break


def main():
    apply = bool(os.getenv("FDL_WORKING"))
    if apply:
        subprocess.run(["dbt", "deps"], check=True)
    build(statcan.catalog(), apply=apply)
    if apply:
        subprocess.run(["dbt", "docs", "generate"], check=True)


if __name__ == "__main__":
    main()
