# Подключение трёх Google-таблиц к одному сервисному аккаунту

## Структура

- Stitch — отдельная Google-таблица
- Jasper — отдельная Google-таблица
- Ross — отдельная Google-таблица

В каждой Google-таблице должны существовать листы с точными названиями:

- RP2
- RP3
- RP4
- RP5

## Доступ

Один файл `service-account.json` используется для всех трёх таблиц.

1. Откройте `service-account.json`.
2. Найдите поле `client_email`.
3. Скопируйте этот email.
4. В каждой из трёх Google-таблиц нажмите «Настройки доступа».
5. Добавьте email сервисного аккаунта как читателя.

## Настройка на сайте

Зайдите администратором:

1. Администрирование → Google-синхронизация.
2. Вставьте Spreadsheet ID для Stitch.
3. Вставьте Spreadsheet ID для Jasper.
4. Вставьте Spreadsheet ID для Ross.

Spreadsheet ID находится в ссылке между `/d/` и `/edit`.

Пример:

```text
https://docs.google.com/spreadsheets/d/1AbCdEfGhIjKlMnOp/edit
```

ID:

```text
1AbCdEfGhIjKlMnOp
```

## Обновление существующей базы

Новая версия создаёт дополнительную таблицу базы данных `owner_google_sheet`.
Старую базу удалять не нужно. Один раз выполните:

```bat
flask --app app init-db
```

Затем запустите сайт:

```bat
flask --app app run --host=0.0.0.0 --port=5000
```
