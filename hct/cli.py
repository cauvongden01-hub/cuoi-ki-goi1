"""Offline analytics, SQLite live processing and explicit market collection."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

from hct.config import load_config


def demo(raw, db, out, config=None):
    from hct.sources.mock import generate_mock
    from hct.data.clean import clean
    from hct.finance.grid import build_grid
    from hct.analytics.pipeline import score_database
    from hct.analytics.evaluate import evaluate_database
    from hct.analytics.export import export_database
    cfg = deepcopy(load_config() if config is None else config)
    cfg["paths"] = {"raw_db": str(Path(raw).resolve()), "hct_db": str(Path(db).resolve())}
    generate_mock(raw)
    clean(raw, db, cfg)
    build_grid(db, raw, cfg)
    score_database(db, raw, cfg)
    evaluate_database(db, raw)
    return export_database(db, out)


def main(argv=None):
    import sys
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Sức mạnh hàng chờ — xử lý SQLite ngoại tuyến/trực tiếp")
    parser.add_argument("--config", type=Path)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("mock", "clean", "grid", "score", "evaluate", "export", "demo", "live", "collect", "batch"):
        sub = commands.add_parser(name)
        sub.add_argument("--db", type=Path)
        if name != "mock":
            sub.add_argument("--raw", type=Path)
        if name in ("clean", "export", "demo"):
            sub.add_argument("--out", type=Path)
        if name == "live":
            sub.add_argument("--every", type=float, default=30)
            sub.add_argument('--stop-file',type=Path,help=argparse.SUPPRESS)
            sub.add_argument('--wait-for-data',action='store_true',help=argparse.SUPPRESS)
        if name in ('collect','live'):
            sub.add_argument('--parent-pid',type=int,help=argparse.SUPPRESS)
        if name == "collect":
            sub.add_argument('--check-config', action='store_true', help=argparse.SUPPRESS)
            sub.add_argument('--stop-file', type=Path, help=argparse.SUPPRESS)
            sub.add_argument('--status-file', type=Path, help=argparse.SUPPRESS)
            sub.add_argument("--env-file", type=Path, default=Path('.env'))
            sub.add_argument("--ignore-hours", action="store_true", help="Watchdog ngoài giờ; vẫn dừng lúc 15:00")
        if name == 'batch':
            sub.add_argument('--frozen-model',type=Path,required=True)
    args = parser.parse_args(argv)
    cfg = load_config(args.config)
    raw = getattr(args, "raw", None) or Path(cfg["paths"]["raw_db"])
    db = args.db or Path(cfg["paths"]["hct_db"])
    if args.command=='live': db=args.db or Path('data/hct_live.db')
    if args.command == 'demo':
        # Never let the key-free demo overwrite the real collector/UI databases.
        raw = args.raw or Path('out/mock/raw.db')
        db = args.db or Path('out/mock/hct.db')
    try:
        if args.command == 'batch':
            from hct.batch import build_batch
            print(json.dumps(build_batch(raw,db,args.frozen_model,cfg),ensure_ascii=False,indent=2))
        elif args.command == "collect":
            from hct.collector_runtime import configured, Control
            if args.check_config:
                return 0 if configured(args.env_file) else 2
            from hct.process_guard import start_guard
            start_guard(args.parent_pid,args.stop_file)
            from hct.collector import collect
            import logging
            logging.basicConfig(level=logging.INFO, format='%(message)s')
            control=Control(args.stop_file,args.status_file) if args.stop_file else None
            collect(args.db or raw, cfg, env_path=args.env_file, ignore_hours=args.ignore_hours,control=control)
        elif args.command == "mock":
            from hct.sources.mock import generate_mock
            generate_mock(args.db or raw)
        elif args.command == "clean":
            from hct.data.clean import clean
            print(json.dumps(clean(raw, args.out or db, cfg)))
        elif args.command == "grid":
            from hct.finance.grid import build_grid
            build_grid(db, raw, cfg)
        elif args.command == "score":
            from hct.analytics.pipeline import score_database
            cfg["paths"]["raw_db"] = str(raw.resolve())
            score_database(db, raw, cfg)
        elif args.command == "live":
            if db.name.lower() in ('hct.db','hct_demo.db'):
                raise ValueError('Live chỉ ghi DB riêng; hãy dùng data/hct_live.db, không dùng DB phát lại')
            from hct.live import run_live, enable_console_logging
            enable_console_logging()
            print('Live xử lý SQLite; tự dừng 15:00 giờ Việt Nam. Mở Streamlit ở terminal khác để xem giao diện.',flush=True)
            if args.parent_pid:
                from hct.process_guard import start_guard
                start_guard(args.parent_pid,args.stop_file)
            if args.stop_file or args.wait_for_data:
                run_live(raw, db, args.every, cfg, stop_file=args.stop_file, wait_for_data=args.wait_for_data)
            else:
                run_live(raw, db, args.every, cfg)
        elif args.command == "evaluate":
            from hct.analytics.evaluate import evaluate_database
            result = evaluate_database(db, raw)
            print(result["conclusion"])
        elif args.command == "export":
            from hct.analytics.export import export_database
            export_database(db, args.out or Path("out"))
        else:
            destination = args.out or Path('out/mock/results')
            result = demo(raw, db, destination, cfg)
            from tools.reproduce_mock import check_golden
            checked = check_golden(result, db, Path(__file__).resolve().parents[1] / 'fixtures/golden_mock.json')
            (destination / 'golden_check.json').write_text(json.dumps(checked, ensure_ascii=False, indent=2), encoding='utf-8')
            print(json.dumps(checked, ensure_ascii=False))
            print(result["source"])
            print(result["conclusion"])
        return 0
    except KeyboardInterrupt:
        return 0
    except (ValueError, OSError) as error:
        parser.exit(1, f"Không hoàn thành: {error}\n")
