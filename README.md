# Учебный REST API заказов ресторана

Лабораторные работы №4 и №5 развивают одну учебную модель. `lab4/orm-repository` содержит модели SQLAlchemy, CRUD и миграцию Alembic. `lab5/rest-api` добавляет FastAPI и прикладные правила. База SQLite работает локально, в демонстрации используются вымышленные данные.

## Версии и история работ

Для итогового запуска используйте ветку `main`.

- ЛР4 — модели SQLite, репозиторий и Alembic. [Ветка ORM](https://github.com/FeatOZO/restaurant-order-orm-lab/tree/lab4/orm-repository) сохраняет это состояние отдельно. [PR №1](https://github.com/FeatOZO/restaurant-order-orm-lab/pull/1) [одобрен SAKARAawe](https://github.com/FeatOZO/restaurant-order-orm-lab/pull/1#pullrequestreview-6426984128) и объединён в main коммитом [c950fe1](https://github.com/FeatOZO/restaurant-order-orm-lab/commit/c950fe1f9bc9e51fac53a07495c5c3fc827253c0).
- ЛР5 — REST API, прикладные правила, HTTP-тесты и коллекция Postman. Изменения собраны в [PR №2](https://github.com/FeatOZO/restaurant-order-orm-lab/pull/2). Результаты ручного прогона и команды приведены ниже.

## Запуск в PowerShell

Требуется Python 3.11+ со SQLite 3.35+. Выполните из корня проекта в ветке `main` или `lab5/rest-api`.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m app.seed_demo
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8765
```

В Linux или macOS используйте `./.venv/bin/python`. Если `python` ведёт на псевдоним Microsoft Store, укажите полный путь к установленному Python в первой строке. По умолчанию создаётся `restaurant.sqlite3`. Переменная `KPIR_SQLITE_FILE` позволяет указать путь к отдельному локальному файлу. Используйте один и тот же файл при запуске миграции, заполнении справочников и запуске сервиса.

Swagger UI доступен на `http://127.0.0.1:8765/docs`. Для проверки из нового терминала выполните `curl.exe --noproxy "*" http://127.0.0.1:8765/products`.

## API заказов

| Метод | Путь | Вход | Успех | Ошибки |
| --- | --- | --- | --- | --- |
| POST | /orders | `OrderCreate`: `branch_id`, `fulfillment`, `address`, `items` с `product_id` и `quantity` | 201, `OrderOut` и заголовок `Location` | 404 филиал или блюдо, 409 некорректная цена, 422 схема, адрес, повтор позиции или количество |
| GET | /orders | `limit` от 1 до 100, `offset` от 0 | 200, массив `OrderOut` от новых записей к старым | 422 параметры |
| GET | /orders/{order_id} | Положительный ID | 200, `OrderOut` | 404 заказ, 422 ID |
| PATCH | /orders/{order_id}/status | `StatusChange` с `status` | 200, `OrderOut` | 404 заказ, 409 переход или одновременное изменение, 422 ID или схема |
| DELETE | /orders/{order_id} | Положительный ID | 204, пустой ответ | 404 заказ, 409 состояние или одновременное изменение, 422 ID |
| GET | /branches | — | 200, массив `BranchOut` | — |
| GET | /products | — | 200, массив `ProductOut` | — |

Ответ заказа содержит идентификаторы заказа и филиала, способ получения, адрес, статус, позиции и сумму товаров в копейках. Цена единицы берётся из каталога и фиксируется в позиции. Доставка требует адреса. Для самовывоза поле адреса опускается или передаётся как `null`. В заказе 1–50 разных позиций, количество каждого блюда от 1 до 100.

Переходы: `new → confirmed | cancelled`, `confirmed → completed | cancelled`. Повтор текущего статуса возвращает сохранённое состояние. Удалять можно новые и отменённые заказы. Для прикладных ошибок поле `detail` содержит `code` и `message`. Ошибки структуры запроса обрабатывает FastAPI.

## Коллекция Postman

Импортируйте `postman/restaurant-orders.postman_collection.json` в Postman Desktop и выполните запросы по порядку. Примеры ожидают справочники, заполняемые в пустой SQLite командой `python -m app.seed_demo`. В ранее заполненной базе проверьте идентификаторы через первые два запроса и подставьте их в запрос создания. POST фиксирует `orderId` в переменной коллекции. Для удаления подтверждённого заказа сначала выполните отмену. У ответа 204 тело отсутствует.

Коллекция также проверяется через Newman при запущенном API.

```powershell
npx.cmd --yes newman@6.2.1 run .\postman\restaurant-orders.postman_collection.json
```

## Ручная проверка в Postman Desktop

Студент выполнил три запроса к учебному сервису на `http://127.0.0.1:8765`.

| Запрос | Ответ | Время в Postman | Результат |
| --- | --- | --- | --- |
| `GET /products` | `200 OK` | 22 мс | Получен каталог с учебным роллом и удоном. |
| `POST /orders` | `201 Created` | 72 мс | Создан заказ №1 со статусом `new`. Два ролла и один удон стоили 109 000 копеек (1 090 ₽). |
| `PATCH /orders/1/status` | `200 OK` | 32 мс | Статус того же заказа изменён на `confirmed`, сумма сохранилась. |

Время указано для одного ручного прогона. Исходные снимки Postman приложены к отчёту ЛР5. Для воспроизведения запустите сервис, импортируйте [коллекцию](postman/restaurant-orders.postman_collection.json) и выполните «02 Блюда», «03 Создать заказ» и «06 Подтвердить заказ». Коллекция подставит ID из ответа на POST.

## Структура и проверки

`app/main.py` регистрирует маршруты и преобразует доменные ошибки в HTTP. Контроллеры в `app/controllers` используют входные и выходные схемы из `app/schemas`. `app/services` содержит правила и границы транзакций. `app/repositories` выполняет запросы SQLAlchemy к моделям из `app/models`. Для каждого запроса создаётся сессия; запись фиксируется при успешном завершении сервисной операции.

```powershell
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic check
.\.venv\Scripts\python.exe -m pytest -q
```

Тесты применяют Alembic к отдельной временной базе и проверяют ORM, API и отрицательные сценарии. Для отдельного воспроизведения ЛР4 переключитесь в чистом клоне на `lab4/orm-repository` и используйте README этой ветки.

Источник примера структуры: [демонстрация преподавателя, ветка lec_rest](https://github.com/HelterSkelterShow/python_orm/tree/lec_rest).
