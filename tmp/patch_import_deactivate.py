#!/usr/bin/env python3
from pathlib import Path

p = Path("/root/avito-bot/import_avito_xlsx.py")
src = p.read_text()
if "deactivated_stale" in src:
    print("already patched")
    raise SystemExit(0)

old = '''    print(
        f"Imported from {path.name}: parsed={len(listings)} "
        f"inserted={inserted} updated={updated}"
    )


if __name__ == "__main__":'''

new = '''    # Drop stale actives not in this export (catalog = file as source of truth)
    deactivated = 0
    keep_ids = set(listings.keys())
    async with async_session_maker() as session:
        async with session.begin():
            result = await session.execute(select(Item).where(Item.is_active == 1))
            for row in result.scalars().all():
                if row.avito_item_id not in keep_ids:
                    row.is_active = 0
                    row.updated_at = now
                    deactivated += 1

    print(
        f"Imported from {path.name}: parsed={len(listings)} "
        f"inserted={inserted} updated={updated} deactivated_stale={deactivated}"
    )


if __name__ == "__main__":'''

if old not in src:
    raise SystemExit("FAIL: insert point not found")
p.write_text(src.replace(old, new, 1))
print("OK")
