# n8n workflow

`lead-qualification-workflow.json` можно импортировать через меню
**Import from File** в n8n.

Цепочка:

1. `Receive Lead` принимает `POST /webhook/new-lead`.
2. `Validate Lead` проверяет обязательные поля и формат телефона.
3. `Ask Ollama` отправляет запрос локальной LLM.
4. `Build Qualified Lead` проверяет JSON модели и применяет fallback.
5. `Save To Mock CRM` передаёт квалифицированный лид в CRM.
6. `Return Result` возвращает категорию и приоритет Telegram-боту.

После импорта workflow нужно сохранить и опубликовать. До публикации доступен
только test webhook, а бот настроен на production URL.

