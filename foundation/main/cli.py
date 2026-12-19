"""只运行图集复现，不加载任何参考文件。"""
import argparse
import json
from pathlib import Path

from .service import solve_many


def main() -> int:
    """输出 JSON，任一未求解返回 1，命令或文件错误返回 2。"""
    parser = argparse.ArgumentParser(description="PHC-G1.1 图集复现，禁止用于工程合格判定")
    parser.add_argument("keys", nargs="+", help="完整配筋键，可连续输入多个")
    parser.add_argument("--inputs", type=Path, default=Path(__file__).resolve().parents[1]
                        / "data" / "inputs" / "inputs.json")
    args = parser.parse_args()
    try:
        results = solve_many(args.inputs, args.keys)
    except OSError as exc:
        parser.error(str(exc))
    print(json.dumps(results, ensure_ascii=False, allow_nan=False, indent=2))
    return int(any(item["status"] != "OK" for item in results))


if __name__ == "__main__":
    raise SystemExit(main())
