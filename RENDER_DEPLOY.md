# Развёртывание Accounts Site на Render

Проект подготовлен для Render Web Service и PostgreSQL.

## Важное ограничение бесплатного тарифа

Файловая система бесплатного Web Service непостоянна. Поэтому SQLite для рабочих данных не используется. Нужен внешний PostgreSQL с постоянным бесплатным тарифом, например Neon или Supabase. Бесплатная база Render Postgres может иметь срок действия, поэтому для постоянной бесплатной работы лучше внешний PostgreSQL.

## 1. Создайте PostgreSQL

Создайте базу у выбранного провайдера и скопируйте строку подключения. Пример:

```text
postgresql://USER:PASSWORD@HOST/DATABASE?sslmode=require
```

## 2. Загрузите проект на GitHub

Не добавляйте в репозиторий:

- `.env`
- `service-account.json`
- файлы `*.db`

Они уже перечислены в `.gitignore`.

## 3. Создайте Blueprint на Render

1. Откройте Render Dashboard.
2. Нажмите **New → Blueprint**.
3. Подключите GitHub-репозиторий.
4. Render найдёт `render.yaml`.
5. В поле `DATABASE_URL` вставьте строку подключения PostgreSQL.
6. Подтвердите создание сервиса.

При первом запуске автоматически создаются таблицы и пользователь:

```text
Логин: admin
Пароль: admin123
```

Сразу после входа создайте нового администратора с надёжным паролем. После этого исходного пользователя желательно деактивировать или удалить вручную из базы в следующей версии приложения.

## 4. Добавьте Google service account как Secret File

1. В Render откройте Web Service.
2. Перейдите **Environment**.
3. В разделе **Secret Files** нажмите **Add Secret File**.
4. Filename: `service-account.json`.
5. В Contents вставьте полное содержимое локального JSON-файла.
6. Сохраните изменения.

В приложении используется путь:

```text
/etc/secrets/service-account.json
```

Email из поля `client_email` этого JSON должен иметь доступ «Читатель» ко всем трём Google-таблицам Stitch, Jasper и Ross.

## 5. Настройте таблицы

После входа откройте:

```text
Администрирование → Google-синхронизация
```

Укажите отдельный Spreadsheet ID для Stitch, Jasper и Ross. В каждой таблице должны быть листы `RP2`, `RP3`, `RP4`, `RP5`.

## Проверка и диагностика

Health check:

```text
https://ВАШ-СЕРВИС.onrender.com/health
```

Ожидаемый ответ:

```json
{"ok": true}
```

Логи доступны во вкладке **Logs** сервиса Render.

## Локальный запуск

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
flask --app app init-db
flask --app app run --debug
```

На Windows активация окружения:

```bat
.venv\Scripts\activate
```
