#!/usr/bin/env python3
"""Pre-release smoke: panic decode, reboot intake, forget, duplicates, regressions."""
from __future__ import annotations

import asyncio
import sys

FAILURES: list[str] = []


def ok(name: str) -> None:
    print(f"  OK  {name}")


def fail(name: str, detail: str) -> None:
    print(f"  FAIL {name}: {detail}")
    FAILURES.append(f"{name}: {detail}")


def test_panic_decoder() -> None:
    from app.services.panic_decoder import (
        decode_panic_text,
        diagnosis_for_avito,
        extract_panic_fields,
        build_text_sensor_hit,
        match_rules,
        build_smc_hit,
    )

    # 1) iPhone 11 thermalmonitord + mic2 (live case)
    ocr11 = (
        "product: iPhone12,1\n"
        "PanicString:\n"
        "userspace watchdog timeout: no successful checkins from thermalmonitord "
        "mask mic2 service: backboardd\n"
    )
    plain = diagnosis_for_avito(decode_panic_text(ocr11, model_hint="iPhone 11"))
    if "нижний шлейф" in plain.lower() and "mic2" not in plain.lower():
        fail("mic2_11", "still bottom flex")
    elif "вспышк" in plain.lower() or "кнопк" in plain.lower() or "mic2" in plain.lower():
        ok("mic2_11 → flash/power flex")
    else:
        fail("mic2_11", plain[:120])

    # 2) 16 Pro barometer not bottom flex on first reply
    smc16 = (
        "product : iPhone17,2\n"
        "SMC PANIC target/d94/target.cpp\n"
        "S.sensor array 0 - 4 is 0x0, 0x300000, 0x0, 0x0, 0x0\n"
    )
    p16 = diagnosis_for_avito(decode_panic_text(smc16))
    if "барометр" not in p16.lower():
        fail("16_barometer", p16[:100])
    elif "нижнем шлейфе" in p16.lower() and "отдельный" not in p16.lower():
        fail("16_barometer_steps", "says on bottom flex in steps")
    else:
        ok("16_pro 0x300000 барометр")

    # 3) OCR noise iPhone 11 list + real 16 Pro Max SMC
    noisy = (
        "iPhone 11\niPhone 12\nproduct : iPhone17,2\n"
        "SMC PANIC target/d94/target.cpp\n"
        "S.sensor array 0 - 4 is 0x0, 0x200000, 0x0, 0x0, 0x0\n"
    )
    pn = diagnosis_for_avito(decode_panic_text(noisy, model_hint="iPhone 11"))
    if "16" in pn or "17,2" in pn:
        ok("model priority 16 over OCR 11")
    else:
        fail("model priority", pn[:150])

    # 4) BCM thread list noise (client screenshot)
    bcm = (
        "Thread task pri cpu_usage\n"
        "0xfffffe283b742b0 watchdogd 97\n"
        "com.apple.DriverKit-AppleBCMWLAN 31 5300\n"
        "Panicked task pid 62: watchdogd\n"
    )
    rules = match_rules(bcm)
    if rules and "Wi" in rules[0].family:
        fail("bcm_noise", rules[0].family)
    from app.services.panic_decoder import build_incomplete_panic_hit

    inc = build_incomplete_panic_hit(bcm)
    if not inc:
        fail("incomplete_ocr", "no incomplete hit")
    else:
        plain_b = diagnosis_for_avito(decode_panic_text(bcm, model_hint="iPhone 11 Pro Max"))
        if "Wi‑Fi" in plain_b and "не диагноз" not in plain_b:
            fail("bcm_client", "still wifi diagnosis")
        else:
            ok("BCM cpu list → not Wi‑Fi verdict")

    # 5) bare watchdog no bottom flex
    wd = "userspace watchdog timeout: no successful checkins from powerd\n"
    pw = diagnosis_for_avito(decode_panic_text(wd))
    if "неисправная деталь: нижний" in pw.lower():
        fail("bare_watchdog", pw[:100])
    else:
        ok("bare watchdog soft")

    # 6) backspace regex — mic2 from thermal block
    blob = "watchdog timeout thermalmonitord x " + "y" * 100 + " mic2 z"
    th = build_text_sensor_hit(blob)
    if not th or "mic2" not in th.family:
        fail("mic2_regex", repr(th))
    else:
        ok("mic2 long gap regex")


def test_reboot_and_catalog() -> None:
    from app.services.faq_rules import (
        answer_reboot_intake,
        panic_part_to_catalog_query,
        panic_part_defers_catalog,
        model_has_separate_barometer,
        pick_duplicate_short_reply,
        extract_panic_diagnosis_model_part,
    )

    hist = [
        {"role": "user", "content": "iPhone 11 Pro Max"},
        {"role": "assistant", "content": "Понял, iPhone 11 Pro Max. Уходит в перезагрузку?"},
    ]
    r = answer_reboot_intake("цикличная перезагрузка", history=hist)
    if not r or "напишите модель" in (r or "").lower() or "для начала" in (r or "").lower():
        fail("reboot_intake_model", r or "None")
    elif "panic" not in (r or "").lower():
        fail("reboot_intake_panic", r[:80])
    else:
        ok("reboot intake after model in history")

    if model_has_separate_barometer("iPhone 16 Pro") and not model_has_separate_barometer(
        "iPhone 15"
    ):
        ok("barometer gen helper")
    else:
        fail("barometer gen helper", "")

    q = panic_part_to_catalog_query("iPhone 16 Pro Max", "барометр")
    if q and "нижний" in q.lower():
        fail("catalog 16 barometer", q)
    elif q and "барометр" in q.lower():
        ok("catalog 16 → барометр")
    else:
        fail("catalog 16 barometer", repr(q))

    if panic_part_defers_catalog("барометр") and not panic_part_defers_catalog(
        "нижний шлейф"
    ):
        ok("defer catalog for sensor-only")
    else:
        fail("defer catalog", "")

    g = pick_duplicate_short_reply("Здравствуйте")
    if "выше" in g.lower():
        fail("greeting duplicate", g)
    else:
        ok(f"greeting dup → {g[:40]}")


def test_forget_helpers() -> None:
    from app.services.chat_history_reset import (
        resolve_forget_target,
        get_admin_focus_avito_chat,
        set_admin_focus_avito_chat,
    )

    set_admin_focus_avito_chat("u2i-test-focus-123")
    if get_admin_focus_avito_chat() != "u2i-test-focus-123":
        fail("focus redis", get_admin_focus_avito_chat())
    else:
        ok("forget focus chat redis")

    t = resolve_forget_target("", reply_blob="notify\n<code>reply:u2i-abc~x</code>")
    if t != "u2i-abc~x":
        fail("resolve reply", t)
    else:
        ok("resolve_forget reply blob")

    t2 = resolve_forget_target("last")
    if t2 != "u2i-test-focus-123":
        fail("resolve last", t2)
    else:
        ok("resolve_forget last")


def test_compile_imports() -> None:
    import importlib

    for mod in (
        "app.services.panic_decoder",
        "app.services.faq_rules",
        "app.services.conversation_service",
        "app.services.chat_history_reset",
        "app.api.webhook",
    ):
        try:
            importlib.reload(importlib.import_module(mod))
            ok(f"import {mod}")
        except Exception as e:
            fail(f"import {mod}", str(e))


async def test_avito_search_optional() -> None:
    try:
        from app.services.conversation_service import ConversationService
        from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
        from sqlalchemy.orm import sessionmaker
        from app.core.config import settings

        engine = create_async_engine(settings.DATABASE_URL)
        Session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        async with Session() as s:
            svc = ConversationService(s)
            diag = (
                "Ошибка: thermal / Missing sensor → mic2\n"
                "Неисправная деталь: задний микрофон у вспышки → шлейф кнопки питания / вспышки\n"
                "Модель: iPhone 11 Pro Max"
            )
            block = await svc.build_panic_catalog_appendix(
                diag, model_hint="iPhone 11 Pro Max", force=True, limit=2
            )
            if block and "нижний шлейф" in block.lower() and "кнопк" not in block.lower():
                fail("catalog appendix mic2", block[:80])
            elif block:
                ok(f"catalog appendix mic2 ({len(block)} chars)")
            else:
                ok("catalog appendix empty (no lots) — ok")
    except Exception as e:
        fail("catalog appendix async", str(e))


def main() -> int:
    print("=== smoke pre-release ===")
    print("-- panic_decoder --")
    test_panic_decoder()
    print("-- reboot / catalog / dup --")
    test_reboot_and_catalog()
    print("-- forget --")
    test_forget_helpers()
    print("-- imports --")
    test_compile_imports()
    print("-- async catalog --")
    asyncio.run(test_avito_search_optional())
    print("=== summary ===")
    if FAILURES:
        print(f"FAILED {len(FAILURES)}")
        for f in FAILURES:
            print(" •", f)
        return 1
    print("ALL PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())