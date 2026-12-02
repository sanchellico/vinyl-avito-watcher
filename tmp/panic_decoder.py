"""Decode iPhone panic-full / Analytics logs for service diagnostics (RU)."""
from __future__ import annotations

import base64
import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

import httpx
import structlog

from app.core.config import get_settings

logger = structlog.get_logger()

YANDEX_VISION_URL = "https://vision.api.cloud.yandex.net/vision/v1/batchAnalyze"


@dataclass
class PanicHit:
    family: str
    likely: str
    detail: str
    confidence: str  # высокая / средняя / низкая
    steps: str


# Order matters: first match wins for overlapping patterns.
_RULES: List[Tuple[re.Pattern, PanicHit]] = [
    (
        re.compile(
            r"AppleBCMWLAN|BCMWLAN|apcie.*wlan|\bwlan\b.*(?:fail|timeout|trap)",
            re.I,
        ),
        PanicHit(
            "Wi‑Fi / Bluetooth (AppleBCMWLAN)",
            "Модуль Wi‑Fi/BT на плате (иногда антенны/коаксиалы)",
            "Драйвер Wi‑Fi упал или шина к модулю.",
            "средняя",
            "1) Выключите Wi‑Fi и проверьте, уходят ли ребуты.\n"
            "2) Проверьте коаксиальные антенны.\n"
            "3) Если паники продолжаются — модуль Wi‑Fi/BT (плата), не «серый» шлейф экрана.",
        ),
    ),
    (
        re.compile(
            r"userspace watchdog timeout[^\n]{0,80}wifid|"
            r"no successful checkins from wifid",
            re.I,
        ),
        PanicHit(
            "Watchdog: wifid",
            "Сначала ПО; затем Wi‑Fi/BT модуль",
            "Демон wifid не отвечал watchdog.",
            "низкая",
            "1) Бэкап → обновление / чистая прошивка.\n"
            "2) Если после DFU повторяется — Wi‑Fi/BT на плате.",
        ),
    ),
    (
        re.compile(
            r"userspace watchdog timeout[^\n]{0,120}"
            r"(?:thermalmonitord|logd|SpringBoard|backboardd|mediaserverd)",
            re.I,
        ),
        PanicHit(
            "Watchdog: системный процесс",
            "Чаще программный сбой",
            "Userspace watchdog по системному процессу — часто не железо.",
            "низкая",
            "1) Обновление iOS / DFU.\n"
            "2) Железо только если паника стабильно повторяется после чистой прошивки.",
        ),
    ),
    (
        re.compile(
            r"userspace watchdog timeout|"
            r"no successful checkins from (?:powerd|aggregated|nearbyd|bluetoothd)",
            re.I,
        ),
        PanicHit(
            "Watchdog (userspace)",
            "Нижний шлейф (dock) / АКБ / вибро / слуховой — по приоритету",
            "Классический WDT: часто отвалился периферийный шлейф или АКБ без данных.",
            "средняя",
            "1) Нижний (зарядный) шлейф — целостность, коннектор, коррозия.\n"
            "2) АКБ (данные/gas gauge).\n"
            "3) Вибро, слуховой/верхний шлейф.\n"
            "4) Затем контроллер зарядки на плате.",
        ),
    ),
    (
        re.compile(
            r"AOP PANIC[^\n]{0,80}No pulse on|AOP PANIC.*vibrator|AOP.*haptic",
            re.I,
        ),
        PanicHit(
            "AOP PANIC (вибро / codec)",
            "Таптик / вибро или аудио codec",
            "Always-On Processor не видит импульс вибро/аудио.",
            "средняя",
            "1) Вибромотор и его цепь.\n2) Аудио codec на плате при повторе.",
        ),
    ),
    (
        re.compile(r"\bAOP PANIC\b", re.I),
        PanicHit(
            "AOP PANIC",
            "Датчик освещённости / фронт / power-шлейф / отпечаток (по модели)",
            "Сбой Always-On Processor — периферия датчиков.",
            "средняя",
            "1) Шлейф датчиков / фронтальной камеры / proximity.\n"
            "2) Power/volume flex (особенно 7/8-е поколения).\n"
            "3) Микрофон шумоподавления у камеры.",
        ),
    ),
    (
        re.compile(
            r"SMC PANIC|SMC BSC failure|sensor array\s+\d+\s*-\s*\d+\s+is",
            re.I,
        ),
        PanicHit(
            "SMC PANIC (датчик / sensor array)",
            "Обязательный датчик на шлейфе (модель+код!)",
            "SMC не получает ответ от обязательного сенсора. Код в sensor array "
            "зависит от модели — один и тот же hex на 14 и 15 значит разное.",
            "высокая",
            "1) Выпишите non-zero значение sensor array (dec и hex).\n"
            "2) Сопоставьте с моделью (product / iPhone N).\n"
            "3) Частые кандидаты: нижний шлейф, proximity/фронт, wireless coil, "
            "крышка с магнитами/датчиками.\n"
            "4) Не меняйте всё подряд — сначала шлейф по коду.",
        ),
    ),
    (
        re.compile(
            r"missing sensor|Failed to read sensor|sensor.*timed?\s*out",
            re.I,
        ),
        PanicHit(
            "Missing / failed sensor",
            "Шлейф с датчиком (по имени сенсора в логе)",
            "Именованный сенсор не отвечает.",
            "средняя",
            "Найдите имя сенсора в PanicString и меняйте соответствующий шлейф "
            "(нижний / фронт / ambient / крышка).",
        ),
    ),
    (
        re.compile(r"\bANS2\b|\bnvme\b|AppleANS|storage.*panic|NAND", re.I),
        PanicHit(
            "Накопитель (ANS2 / NVMe)",
            "NAND / контроллер памяти на плате",
            "Сбой шины накопителя.",
            "высокая",
            "Это плата (NAND), не шлейф. Диагностика/прошивка осторожно; часто донор/swap.",
        ),
    ),
    (
        re.compile(r"\bSEP\b|AppleSEP|SecureElement|seputil", re.I),
        PanicHit(
            "SEP (Secure Enclave)",
            "Плата (SEP) / иногда Face ID шлейф при сопутствующих ошибках",
            "Сбой Secure Enclave.",
            "средняя",
            "Часто логика платы. Face ID/TrueDepth проверяйте отдельно, если в логе Pearl/H11ISP.",
        ),
    ),
    (
        re.compile(r"Pearl|H11ISP|AppleBiometricSensor|FaceID|Face ID", re.I),
        PanicHit(
            "Face ID / Pearl / ISP",
            "Шлейф TrueDepth / фронт-сборка; реже плата",
            "Сбой биометрии / ISP камеры.",
            "средняя",
            "1) Сборка TrueDepth + шлейф.\n2) После удара — ещё и плата.",
        ),
    ),
    (
        re.compile(r"multitouch|AppleMultitouch|digitizer|touch.*fail", re.I),
        PanicHit(
            "Multitouch / digitizer",
            "Дисплей / тач / шлейф дисплея",
            "Сбой тачскрина.",
            "средняя",
            "Проверьте дисплейный модуль и коннектор; оригинал vs переклей.",
        ),
    ),
    (
        re.compile(r"AGX|GPU Panic|AppleGPU|IOGPU", re.I),
        PanicHit(
            "GPU (AGX)",
            "SoC / плата (редко софт)",
            "Графический пайплайн.",
            "низкая",
            "DFU первым шагом; при повторе — плата.",
        ),
    ),
    (
        re.compile(r"baseband|AppleBaseband|BBPanic|modem", re.I),
        PanicHit(
            "Baseband / модем",
            "База / модем на плате; антенны сотовой связи",
            "Сотовый модем.",
            "средняя",
            "1) Антенны cellular.\n2) Модем на плате.\n3) SIM/eSIM софт — исключить прошивкой.",
        ),
    ),
    (
        re.compile(r"i2c[^\n]{0,40}(?:NACK|timeout|error)|I2C.*device", re.I),
        PanicHit(
            "I2C device error",
            "Устройство на шине I2C (шлейф/датчик по имени device)",
            "Периферия на I2C не отвечает.",
            "средняя",
            "Смотрите имя device в логе — это ключ к шлейфу (газгейдж АКБ, сенсоры, codec…).",
        ),
    ),
    (
        re.compile(r"thermalmonitord|thermal (?:trip|panic)|overtemp", re.I),
        PanicHit(
            "Thermal",
            "Датчик температуры / шлейф; реже софт",
            "Термомониторинг.",
            "средняя",
            "Проверьте thermal sensor на шлейфе и охлаждение; после прошивки — железо.",
        ),
    ),
    (
        re.compile(r"Tristar|tigris|Hydra|U2|charging.*panic", re.I),
        PanicHit(
            "Зарядка / Tristar·Hydra",
            "Контроллер зарядки на плате + нижний шлейф",
            "Цепь зарядки/USB.",
            "средняя",
            "1) Нижний шлейф и разъём.\n2) Tristar/Hydra (плата).",
        ),
    ),
]


_PRODUCT_RE = re.compile(
    r'"product"\s*:\s*"(iPhone[^"]+)"|'
    r"\b(iPhone\d+,\d+)\b|"
    r"(iPhone\s*(?:SE\s*)?(?:\d{1,2}|X|XR|XS)(?:\s*Pro)?(?:\s*Max)?(?:\s*Plus)?(?:\s*mini)?)",
    re.I,
)
_PANIC_STRING_RE = re.compile(
    r'"panicString"\s*:\s*"((?:\\.|[^"\\])*)"|'
    r"PanicString[:\s]+(.+?)(?:\n\n|\n\"|$)|"
    r"panic\(cpu[^\)]*\):\s*(.+)",
    re.I | re.S,
)
_OS_RE = re.compile(
    r'"os_version"\s*:\s*"([^"]+)"|iPhone OS\s*([\d.]+)',
    re.I,
)


def extract_panic_fields(text: str) -> Dict[str, str]:
    raw = text or ""
    product = ""
    m = _PRODUCT_RE.search(raw)
    if m:
        product = next((g for g in m.groups() if g), "") or ""
    panic = ""
    pm = _PANIC_STRING_RE.search(raw)
    if pm:
        panic = next((g for g in pm.groups() if g), "") or ""
        panic = panic.replace("\\n", "\n").replace('\\"', '"')
    os_ver = ""
    om = _OS_RE.search(raw)
    if om:
        os_ver = next((g for g in om.groups() if g), "") or ""
    blob = panic or raw
    return {
        "product": product.strip(),
        "os_version": os_ver.strip(),
        "panic_string": (panic or "")[:2500],
        "blob": blob[:8000],
    }


def match_rules(blob: str) -> List[PanicHit]:
    hits: List[PanicHit] = []
    seen = set()
    for rx, hit in _RULES:
        if rx.search(blob or ""):
            if hit.family in seen:
                continue
            seen.add(hit.family)
            hits.append(hit)
            if len(hits) >= 3:
                break
    return hits


def looks_like_panic_text(text: str) -> bool:
    t = (text or "").lower()
    if not t or len(t) < 20:
        return False
    keys = (
        "panic",
        "panicstring",
        "panic-full",
        "bug_type",
        "smc ",
        "watchdog",
        "applebcmwlan",
        "aop panic",
        "sensor array",
        "userspace watchdog",
        "incident_id",
    )
    return any(k in t for k in keys)


def _tg_escape(s: str) -> str:
    return (
        (s or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def format_diagnosis(
    fields: Dict[str, str],
    hits: List[PanicHit],
    *,
    source: str = "текст",
) -> str:
    lines: List[str] = [
        "🔍 <b>Расшифровка panic-лога</b>",
        f"Источник: {source}",
    ]
    if fields.get("product"):
        lines.append(f"Модель (product): <code>{_tg_escape(fields['product'])}</code>")
    if fields.get("os_version"):
        lines.append(f"iOS: <code>{_tg_escape(fields['os_version'])}</code>")

    ps = (fields.get("panic_string") or "").strip()
    if ps:
        short = ps.replace("\n", " ")
        if len(short) > 280:
            short = short[:280] + "…"
        lines.append(f"\n<b>PanicString</b>:\n<code>{_tg_escape(short)}</code>")

    if not hits:
        lines.append(
            "\n⚠️ По известным шаблонам точного совпадения нет.\n"
            "Пришлите фрагмент с <code>panicString</code> текстом или более чёткий скрин.\n"
            "Общие частые причины ребутов без явного кода: нижний шлейф, АКБ, фронт-датчики."
        )
        return "\n".join(lines)

    lines.append("\n<b>Что вероятнее всего</b>:")
    for i, h in enumerate(hits, 1):
        lines.append(
            f"\n{i}) <b>{_tg_escape(h.family)}</b> · уверенность: {h.confidence}\n"
            f"→ Менять/смотреть: <b>{_tg_escape(h.likely)}</b>\n"
            f"{_tg_escape(h.detail)}\n"
            f"<i>Шаги:</i>\n{_tg_escape(h.steps)}"
        )
    lines.append(
        "\n⚠️ Это ориентир для сервиса, не 100% приговор. "
        "Один PanicString бывает у нескольких неисправностей."
    )
    return "\n".join(lines)


def decode_panic_text(text: str, *, source: str = "текст") -> str:
    fields = extract_panic_fields(text)
    hits = match_rules(fields.get("blob") or text)
    return format_diagnosis(fields, hits, source=source)


async def ocr_image_yandex(image_bytes: bytes) -> str:
    """OCR screenshot via Yandex Vision; empty string on failure."""
    settings = get_settings()
    api_key = (settings.YANDEX_API_KEY or "").strip()
    folder = (settings.YANDEX_FOLDER_ID or "").strip()
    if not api_key or not folder:
        raise RuntimeError("YANDEX_API_KEY / YANDEX_FOLDER_ID не заданы")

    payload = {
        "folderId": folder,
        "analyzeSpecs": [
            {
                "content": base64.b64encode(image_bytes).decode("ascii"),
                "features": [
                    {
                        "type": "TEXT_DETECTION",
                        "textDetectionConfig": {
                            "languageCodes": ["en", "ru"],
                        },
                    }
                ],
            }
        ],
    }
    async with httpx.AsyncClient(timeout=45.0) as client:
        r = await client.post(
            YANDEX_VISION_URL,
            json=payload,
            headers={
                "Authorization": f"Api-Key {api_key}",
                "Content-Type": "application/json",
            },
        )
        if r.status_code >= 400:
            logger.error(
                "yandex_vision_ocr_failed",
                status=r.status_code,
                body=r.text[:400],
            )
            r.raise_for_status()
        data = r.json()

    chunks: List[str] = []
    for res in data.get("results") or []:
        for ar in res.get("results") or []:
            td = ar.get("textDetection") or {}
            for page in td.get("pages") or []:
                for block in page.get("blocks") or []:
                    for line in block.get("lines") or []:
                        words = []
                        for w in line.get("words") or []:
                            t = (w.get("text") or "").strip()
                            if t:
                                words.append(t)
                        if words:
                            chunks.append(" ".join(words))
                ft = page.get("fullText") or ""
                if ft:
                    chunks.append(ft)
    text = "\n".join(chunks).strip()
    logger.info("yandex_vision_ocr_ok", chars=len(text))
    return text


async def decode_panic_image(image_bytes: bytes) -> str:
    text = await ocr_image_yandex(image_bytes)
    if not text or len(text) < 15:
        return (
            "Не смог прочитать текст со скрина. "
            "Пришлите файл <code>panic-full-…ips</code> или скопируйте PanicString текстом "
            "с подписью /panic."
        )
    body = decode_panic_text(text, source="фото (OCR)")
    if not looks_like_panic_text(text) and "panic" not in text.lower():
        preview = _tg_escape(text[:400].replace("\n", " "))
        return f"{body}\n\n<i>OCR фрагмент:</i>\n<code>{preview}</code>"
    return body


async def decode_panic_file(name: str, data: bytes) -> str:
    lower = (name or "").lower()
    if lower.endswith((".png", ".jpg", ".jpeg", ".webp", ".heic", ".gif")):
        return await decode_panic_image(data)
    try:
        text = data.decode("utf-8", errors="replace")
    except Exception:
        text = data.decode("latin-1", errors="replace")
    if not text.strip():
        return "Файл пустой."
    return decode_panic_text(
        text, source=f"файл <code>{_tg_escape(name or 'log')}</code>"
    )


PANIC_HELP = (
    "🔬 <b>Panic-лог iPhone</b>\n\n"
    "Пришлите одно из:\n"
    "• фото / скрин Analytics → panic-full\n"
    "• файл <code>.ips</code> / <code>.txt</code>\n"
    "• текст PanicString\n\n"
    "Подпись или команда: <code>/panic</code>\n\n"
    "Бот вытащит PanicString и скажет, на что похоже "
    "(шлейф / Wi‑Fi модуль / плата и т.д.)."
)
