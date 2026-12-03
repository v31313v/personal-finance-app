# Архитектура проекта
Приложение работает по схеме: браузер -> HTTPServer на 127.0.0.1 -> класс Ledger -> SQLite.

## База данных
Таблица `operations`:
- id (INTEGER, PK)
- day (TEXT)
- kind (TEXT: income/expense)
- category (TEXT)
- amount (INTEGER, хранится в копейках)
- note (TEXT)

Суммы хранятся целыми копейками для избежания ошибок округления с плавающей точкой.