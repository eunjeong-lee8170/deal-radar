"""Command line entry point.

    python -m dealradar --demo --local      # fictional data, images saved to ./demo_out, no tokens needed
    python -m dealradar --demo              # same, sent to Telegram if TELEGRAM_* is set
    python -m dealradar --once              # one real cycle with the sources in config.toml
    python -m dealradar                     # run as a service
"""
from __future__ import annotations

import argparse
import logging
import sys

from . import __version__
from .config import EXAMPLE_CONFIG, Secrets, load_dotenv_if_present, load_settings
from .http import PoliteClient
from .i18n import Translator
from .logging_utils import setup_logging
from .notify.local import LocalNotifier
from .notify.telegram import TelegramNotifier
from .runner import Runner
from .sources import DemoSource, RssSource
from .storage import Storage
from .verify import LLMVerifier

log = logging.getLogger("dealradar")
MARK = {True: "✓", False: "✗", None: "–"}


def run_demo(args: argparse.Namespace) -> int:
    settings = load_settings(args.config or EXAMPLE_CONFIG)
    if args.lang:
        settings.lang = args.lang
    secrets = Secrets.from_env()
    t = Translator(settings.lang, settings.currency)
    use_telegram = not args.local and secrets.telegram_token and secrets.telegram_chat_id
    if not args.local and not use_telegram:
        print("TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID not set - saving images locally instead.\n")
    notifier = (TelegramNotifier(secrets.telegram_token, secrets.telegram_chat_id, t, settings.send_chart)
                if use_telegram else LocalNotifier(args.out, t))
    verifier = LLMVerifier.from_settings(settings.verify, secrets)
    runner = Runner(settings, secrets, [DemoSource()], notifier, Storage(":memory:"), t, verifier)

    candidates = DemoSource().fetch()
    alerts = 0
    print(f"deal-radar {__version__} demo - {len(candidates)} fictional listings\n")
    for i, c in enumerate(candidates, 1):
        d = runner.judge(c)
        print(f"[{i}/{len(candidates)}] {c.title}  {t.money(c.price)}")
        if c.extra.get("store_says"):
            print(f"      (store says: {c.extra['store_says']})")
        for s in d.steps:
            print(f"   {MARK[s.ok]} {s.name}: {s.detail}")
        if d.alert:
            sent = notifier.send_deal(c, d)
            alerts += sent
            print("   → ALERT" + ("" if sent else " (sending failed)") + "\n")
        else:
            print("   → no alert\n")
    print(f"Summary: {alerts} alert(s), {len(candidates) - alerts} filtered out.")
    if isinstance(notifier, LocalNotifier):
        print(f"Images saved to {notifier.out.resolve()}:")
        for p in notifier.saved:
            print(f"  - {p.name}")
    return 0


def run_service(args: argparse.Namespace) -> int:
    settings = load_settings(args.config)
    if args.lang:
        settings.lang = args.lang
    secrets = Secrets.from_env()
    t = Translator(settings.lang, settings.currency)
    storage = Storage(settings.db_path)
    if args.local:
        notifier = LocalNotifier(args.out, t)
    elif secrets.telegram_token and secrets.telegram_chat_id:
        notifier = TelegramNotifier(secrets.telegram_token, secrets.telegram_chat_id, t, settings.send_chart)
    else:
        print("Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID (see .env.example) or use --local.", file=sys.stderr)
        return 2
    client = PoliteClient(settings.http, storage)
    sources = [RssSource(cfg, client) for cfg in settings.rss]
    if not sources:
        print("No sources configured. Add [[sources.rss]] to config.toml or try --demo.", file=sys.stderr)
        return 2

    def warn(msg: str) -> None:
        n, err = msg.split("|", 1)
        notifier.send_text(t("ai.warn", n=n, err=err))

    verifier = LLMVerifier.from_settings(settings.verify, secrets, warn)
    runner = Runner(settings, secrets, sources, notifier, storage, t, verifier)
    if args.once:
        s = runner.run_once()
        log.info("checked %d, alerts %d, errors %d", s.checked, s.alerts, s.errors)
        return 0
    runner.run_forever()
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="dealradar", description=__doc__.splitlines()[0])
    p.add_argument("--demo", action="store_true", help="run the pipeline on fictional demo data")
    p.add_argument("--local", action="store_true", help="save alert images to a folder instead of Telegram")
    p.add_argument("--out", default="demo_out", help="output folder for --local (default: ./demo_out)")
    p.add_argument("--once", action="store_true", help="run a single cycle and exit")
    p.add_argument("--config", help="path to config.toml (default: ./config.toml, then config.example.toml)")
    p.add_argument("--lang", choices=["en", "ko"], help="override the language in config.toml")
    p.add_argument("--log-file", help="also write logs here (rotated at 5 MB)")
    p.add_argument("--version", action="version", version=f"deal-radar {__version__}")
    args = p.parse_args(argv)

    load_dotenv_if_present()
    setup_logging(args.log_file, logging.WARNING if args.demo else logging.INFO)
    return run_demo(args) if args.demo else run_service(args)


if __name__ == "__main__":
    sys.exit(main())
