# --- Живой разбор перезагрузок: модель → panic, без канцелярита ---

_REBOOT_SYMPTOM_RE = re.compile(
    r"перезагруз|перезапу continuum|ребут|reboot|boot\s*loop|"
    r"уходит\s+в\s+перезапуск|сам\w*\s+перезагруж|каждые\s+\d+\s*мин|"
    r"цикл\w*\s+перезагруз|постоянно\s+перезагруж|"
    r"трабл.{0,30}(?:iphone|айфон)|проблем\w*.{0,30}(?:перезагруз|ребут)",
    re.IGNORECASE,
)

# fix typo below when inserting - continuum was accidental
