# Vinyl Avito Watcher

Мониторит объявления с винилом на Avito (вся Россия) и публикует новые лоты в Telegram-канал.

## Возможности

- Общий поток по запросам (`винил пластинка`, …) в диапазоне цен
- Watchlist конкретных альбомов (`/watch Artist - Album | 4000`)
- Дедуп по `item_id` (SQLite)
- Первый цикл — bootstrap без спама старыми лотами

## Быстрый старт

1. Скопируйте `config.example.json` → `config.json`, укажите `token` и `channel_id`
2. Добавьте бота **админом** в канал
3. `python3 -m venv venv && ./venv/bin/pip install -r requirements.txt`
4. `./venv/bin/python bot.py`

## Команды боту в личку

- `/watch Pink Floyd - Dark Side | 5000`
- `/list` `/unwatch 2` `/status` `/scan`

## Avito firewall

С датацентровых IP Avito часто отвечает captcha. Тогда в `config.json`:

```json
"avito_proxy": "socks5://user:pass@host:port"
```

Нужен **residential** SOCKS5/HTTP proxy (RU).
