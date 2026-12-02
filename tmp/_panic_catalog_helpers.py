def extract_panic_diagnosis_model_part(text: str) -> tuple:
    # From diagnosis reply → (model, part_line).
    raw = text or ""
    plain = re.sub(r"<[^>]+>", "", raw)
    model = ""
    m = re.search(
        r"(?:Модель\s*\(product\)|Модель)\s*:\s*(.+?)(?:\n|$)",
        plain,
        re.I,
    )
    if m:
        model = m.group(1).strip()
    if not model:
        from app.services.panic_decoder import extract_model_hint_from_text

        model = extract_model_hint_from_text(plain) or ""
    part = ""
    pm = re.search(
        r"[Нн]еисправная\s+деталь\s*:\s*(.+?)(?:\n|$)",
        plain,
    )
    if pm:
        part = pm.group(1).strip(" .;*")
    if not part:
        pm = re.search(r"0x[0-9A-Fa-f]+\s*→\s*([^\.\n|]+)", plain)
        if pm:
            part = pm.group(1).strip()
    return model, part


def panic_part_to_catalog_query(model: str, part: str) -> Optional[str]:
    # Map diagnosed part to Avito catalog search query.
    model_s = (model or "").strip()
    model_s = re.sub(r"iphone\s*", "iphone ", model_s, flags=re.I).strip()
    part_l = _t(part or "")
    if not part_l:
        return None

    def q(piece: str) -> str:
        piece = piece.strip()
        if model_s:
            return f"{piece} {model_s}".strip()
        return piece

    if re.search(r"фронт|proximity|truedepth|true\s*depth|датчик\w*\s+приближ", part_l):
        return q("верхний шлейф")
    if re.search(r"беспровод|wireless|крышк", part_l):
        return q("крышка")
    if re.search(r"нижн|зарядк|барометр|air-pressure|системн|разъ[её]м", part_l):
        return q("нижний шлейф")
    if re.search(r"кнопк\w*\s+питан|power\s*button|включен", part_l):
        return q("шлейф кнопки")
    if re.search(r"громкост|volume", part_l):
        return q("шлейф кнопок")
    if re.search(r"вибро|taptic|таптик", part_l):
        return q("вибромотор")
    if re.search(r"акб|батаре|аккумул|gas\s*gauge", part_l):
        return q("аккумулятор")
    if re.search(r"дисплей|экран|подсвет|backlight|tcon|dcp", part_l):
        return q("дисплей")
    if re.search(r"основн\w*\s+камер|dart-disp", part_l):
        return q("камера")
    if re.search(r"wi-?fi|wlan|bluetooth", part_l):
        return q("материнская плата")
    if re.search(r"плат|sep|soc|процессор|nand|память", part_l):
        return q("материнская плата")
    if re.search(r"динамик|speaker", part_l):
        return q("динамик")
    if "шлейф" in part_l:
        return q("шлейф")
    words = re.findall(r"[a-zA-Zа-яА-ЯёЁ0-9\-]+", part or "")
    if not words:
        return None
    return q(" ".join(words[:4]))


def format_panic_catalog_block(results: List[Dict[str, Any]], query: str) -> str:
    if not results:
        return (
            f"В каталоге сейчас не вижу лотов по «{query}» — "
            "наличие уточню отдельно, если нужно."
        )
    lines = [f"По этой неисправности в каталоге («{query}»):"]
    for sr in results[:5]:
        price = sr.get("price")
        price_s = f"{price}₽" if price is not None else "—"
        lines.append(
            f"• {sr.get('title') or 'Лот'} — {price_s}\n"
            f"{sr.get('url') or ''}"
        )
    return "\n".join(lines).strip()


_PANIC_PRICE_FOLLOWUP_RE = re.compile(
    r"сколько\s+стоит|поч[её]м|цена|стоимост|есть\s+в\s+наличи|"
    r"ссылк|скинь\s+лот|покаж\w*\s+(?:лот|объявлен|вариант)|"
    r"найд[её]тся|есть\s+шлейф|есть\s+акб|есть\s+детал|"
    r"можно\s+купить|где\s+взять|подбер\w*",
    re.IGNORECASE,
)


def is_panic_catalog_followup_ask(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    # After diagnosis: price/availability → catalog dump, no DIY/service Q.
    if not _PANIC_PRICE_FOLLOWUP_RE.search(message or ""):
        return False
    for m in reversed(history or []):
        if m.get("role") != "assistant":
            continue
        if is_panic_diagnosis_reply(m.get("content") or ""):
            return True
        break
    return False
