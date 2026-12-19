"""只运行图集复现，不加载任何参考文件。"""
import argparse
import json
from pathlib import Path

from foundation.core.interaction import PROCESSES
from .service import capacity_at_n, interaction_curve, solve_many


def main() -> int:
    """输出 JSON，任一未求解返回 1，命令或文件错误返回 2。"""
    parser = argparse.ArgumentParser(description="PHC-G1.1 图集复现，禁止用于工程合格判定")
    parser.add_argument("keys", nargs="+", help="完整配筋键，可连续输入多个")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--curve", action="store_true", help="输出 G3 待核候选曲线")
    mode.add_argument("--n-kn", type=float, help="指定轴力 kN，受压为正")
    parser.add_argument("--process", choices=PROCESSES, help="曲线和指定轴力必须明确工艺")
    parser.add_argument("--steps", type=int, help="曲线每段等分数，默认 64")
    parser.add_argument("--inputs", type=Path, default=Path(__file__).resolve().parents[1]
                        / "data" / "inputs" / "inputs.json")
    args = parser.parse_args()
    try:
        if (args.curve or args.n_kn is not None) != bool(args.process):
            parser.error("--curve 或 --n-kn 必须与 --process 配套使用")
        if args.steps is not None and not args.curve:
            parser.error("--steps 只用于 --curve")
        if args.curve:
            steps = 64 if args.steps is None else args.steps
            results = [interaction_curve(args.inputs, k, args.process, steps) for k in args.keys]
        elif args.n_kn is not None:
            results = [capacity_at_n(args.inputs, k, args.process, args.n_kn) for k in args.keys]
        else:
            results = solve_many(args.inputs, args.keys)
    except OSError as exc:
        parser.error(str(exc))
    print(json.dumps(results, ensure_ascii=False, allow_nan=False, indent=2))
    return int(any(item["status"] != "OK" for item in results))


if __name__ == "__main__":
    raise SystemExit(main())
