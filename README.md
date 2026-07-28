# AI Lead Qualifier Bot

Pet-проект для позиции junior AI/automation developer. Telegram-бот собирает
заявку клиента девелопера, а n8n управляет процессом квалификации через
локальную LLM и передаёт результат в mock CRM.

## Сценарий

1. Бот на `aiogram` собирает имя, телефон и описание запроса.
2. Бот отправляет исходную заявку в webhook n8n.
3. n8n проверяет обязательные поля и вызывает Ollama по HTTP API.
4. Ответ LLM валидируется. При ошибке используется fallback по правилам.
5. Квалифицированный лид отправляется в mock CRM.
6. n8n возвращает категорию и приоритет Telegram-боту.
7. Если workflow недоступен, бот сохраняет заявку локально.

```text
Telegram
   |
   v
Python / aiogram
   |
   v
n8n Webhook ---> Ollama /api/chat
   |
   v
Mock CRM REST API ---> data/mock_crm_leads.jsonl

Ошибка n8n ---> data/failed_leads.jsonl
```

Экспорт workflow: [`n8n/lead-qualification-workflow.json`](n8n/lead-qualification-workflow.json).

## Быстрый запуск

Понадобятся Docker Desktop, Python 3.11+, Telegram-бот от `@BotFather` и,
необязательно, Ollama.

Создайте локальные настройки:

```powershell
Copy-Item .env.example .env
```

Добавьте в `.env` Telegram-токен:

```dotenv
TELEGRAM_BOT_TOKEN=123456:replace_me
```

Если хотите увидеть настоящую AI-классификацию, установите Ollama:

```powershell
ollama pull gemma3:1b
```

Без работающей Ollama workflow не упадёт — он применит классификацию по
правилам и пометит источник как `rules`.

### 1. Запустить n8n и mock CRM

```powershell
docker compose up -d n8n mock-crm
```

Откройте `http://127.0.0.1:5678`, создайте локального пользователя и
импортируйте `n8n/lead-qualification-workflow.json` через
**Import from File**. Затем сохраните и опубликуйте workflow.

Либо импортируйте и опубликуйте его командами:

```powershell
docker compose exec -T n8n n8n import:workflow `
  --input=/workflows/lead-qualification-workflow.json
docker compose exec -T n8n n8n publish:workflow `
  --id=aiLeadQualification
docker compose restart n8n
```

Mock CRM доступна на `http://127.0.0.1:8081/leads`.

### 2. Запустить Telegram-бота

Вариант через Docker:

```powershell
docker compose --profile bot up -d bot
```

Вариант через локальный Python:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m src.bot
```

Локальный бот отправляет заявки по адресу:

```dotenv
AUTOMATION_WEBHOOK_URL=http://127.0.0.1:5678/webhook/new-lead
```

## Проверка без Telegram

После публикации workflow его можно вызвать обычным HTTP-запросом:

```powershell
$body = @{
  id = "demo-1"
  created_at = (Get-Date).ToUniversalTime().ToString("o")
  telegram_user_id = 42
  telegram_username = "demo"
  name = "Иван"
  phone = "+79991234567"
  request = "Хочу двухкомнатную квартиру до 8 млн, нужна ипотека"
} | ConvertTo-Json

Invoke-RestMethod `
  -Method Post `
  -Uri "http://127.0.0.1:5678/webhook/new-lead" `
  -ContentType "application/json" `
  -Body $body
```

## Тесты

```powershell
pytest -q
```

Проверяются нормализация телефона, формирование payload для n8n и настоящие
HTTP-запросы к mock CRM, включая защиту от дубликатов.

## Что показать на собеседовании

1. Canvas n8n и последовательность узлов.
2. Telegram-диалог с заявкой.
3. Execution в n8n и сырой JSON от Ollama.
4. Проверку полей и fallback при выключенной Ollama.
5. Запись квалифицированного лида в mock CRM.
6. Резервный JSONL-файл при выключенном n8n.
7. `README.md`, `PROMPTS.md` и тесты.

## Почему здесь нет AI Agent node

Для классификации достаточно детерминированной цепочки: один вызов LLM,
строгая проверка результата и понятный fallback. Полноценный агент с памятью
и инструментами здесь только усложнил бы проект и сделал поведение менее
предсказуемым.

## Ограничения демо

- workflow нужно вручную импортировать и опубликовать;
- FSM бота хранится в памяти;
- mock CRM использует JSONL вместо базы данных;
- webhook не защищён авторизацией;
- production-версии потребуются HTTPS, секреты, постоянное хранилище,
  мониторинг и политика обработки персональных данных.
