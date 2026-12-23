# Lab 4 — TCP File Transfer, Unit-тестування та CI

[![CI](https://github.com/Pinkng01/lab4-4k-WebProg/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Pinkng01/lab4-4k-WebProg/actions/workflows/ci.yml)

## Мета роботи

Доповнити наявний застосунок для передавання файлів через TCP модульними тестами та CI-конвеєром GitHub Actions. Забезпечити автоматичне тестування, контроль покриття коду, збирання та публікацію Docker-образу в GitHub Container Registry (GHCR).

Об'єднано завдання «Unit-тестування програм» та «CI з GitHub Actions» в одному репозиторії. Мінімальне покриття за першою методичкою — 85%, за другою — 90%; у CI застосовано суворіший поріг 90%.

## Структура проєкту

| Компонент | Призначення |
| --- | --- |
| `client.py` | TCP-клієнт для передавання файлів |
| `hard.py` | Багатопотоковий TCP-сервер для приймання файлів |
| `protocol.py` | Спільний ООП-компонент `FileProtocol` |
| `web.py` | HTTP API на WSGI |
| `tests/` | Модульні та інтеграційні тести pytest |
| `pyproject.toml` | Конфігурація pytest та coverage |
| `requirements*.txt` | Залежності застосунку та тестів |
| `.github/workflows/ci.yml` | Конвеєр GitHub Actions |
| `Dockerfile` | Збирання образу HTTP API з Gunicorn |
| `demo/` | Патчі, використані для демонстрації CI на початковій версії |

Клас `FileProtocol` реалізує чотири методи: `validate_metadata`, `encode_metadata`, `receive_exact`, `decode_metadata`. Для кожного передбачено щонайменше два тести. TCP-клієнт і сервер використовують спільний протокол; HTTP API використовує його для перевірки метаданих.

Маршрути HTTP API: `GET /`, `GET /health`, `POST /api/metadata`, `GET /api/stats`. Останній обчислює статистику розмірів файлів, переданих через параметри `size`.

TCP-сервер за замовчуванням слухає локальний інтерфейс. Протокол навчальний, без шифрування та автентифікації; його не слід відкривати до недовірених мереж. Docker-образ запускає HTTP API, а не TCP-сервер.

## Локальний запуск і тестування

Python 3.12+; у CI використовується Python 3.13. Команди для Windows PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest --cov --cov-report=term-missing --cov-report=html --cov-report=xml --junitxml=reports/junit.xml
.\.venv\Scripts\python.exe -m coverage report --fail-under=90
Start-Process htmlcov\index.html
```

Для Linux замість `.\.venv\Scripts\python.exe` використовується `.venv/bin/python` після створення середовища командою `python3 -m venv .venv`.

Запуск TCP-сервера і клієнта в окремих терміналах:

```powershell
python hard.py
```

```powershell
Set-Content -Path sample.txt -Value 'Test file'
python client.py sample.txt
```

Запуск HTTP API без Docker: `python web.py`. Перевірка: `http://127.0.0.1:8000/health`.

## CI-конвеєр

Workflow запускається під час push до `main`, push тегів `v*`, pull request до `main` та вручну. Job `test` встановлює залежності з кешуванням pip, виконує pytest, перевіряє поріг покриття `COVERAGE_MIN=90` та формує звіти. У разі недостатнього покриття створюється анотація з фактичним відсотком. Job `docker` залежить від `test` через `needs: test`, використовує Buildx і кеш шарів. Якщо тести або перевірка покриття провалені, Docker job пропускається.

Образ публікується в GHCR лише для push; у PR і при ручному запуску виконується тільки збирання. Використовується вбудований `GITHUB_TOKEN`, без паролів у YAML. Теги: `sha-…`, `main`, `latest`, а для релізу `v1.0.0` — `1.0.0`.

Артефакт `test-reports` містить `coverage.xml`, `reports/junit.xml`, `htmlcov/`. Звіти завантажуються також при провалених тестах, якщо файли сформовано. HTML-звіт відкривається через `htmlcov/index.html` після розпакування артефакту.

## Результати виконання

Перший запуск CI у GitHub Actions завершився успішно за 59 с. Обидва jobs виконано; покриття становило 100%. У [Pull Request #1](https://github.com/Pinkng01/lab4-4k-WebProg/pull/1) продемонстровано негативні сценарії та відновлення працездатності. Після виправлення тесту зміни злиті до `main`.

| Сценарій | Результат у GitHub Actions | Коміт |
| --- | --- | --- |
| Початковий CI | Успішно | [71433f6](https://github.com/Pinkng01/lab4-4k-WebProg/commit/71433f6) |
| Новий маршрут без тестів | Помилка перевірки, Docker job пропущено | [75d2715](https://github.com/Pinkng01/lab4-4k-WebProg/commit/75d2715) |
| Додавання тестів | Обидві перевірки успішні | [31e21a3](https://github.com/Pinkng01/lab4-4k-WebProg/commit/31e21a3) |
| Навмисно неправильне твердження у тесті | Помилка перевірки, Docker job пропущено | [9793678](https://github.com/Pinkng01/lab4-4k-WebProg/commit/9793678) |
| Виправлення тесту | Перевірки успішні, PR злитий | [Merge 2a02000](https://github.com/Pinkng01/lab4-4k-WebProg/commit/2a02000) |

Під час попереднього локального тестування базова версія пройшла 37 тестів із покриттям 100%; додавання непокритого маршруту знизило покриття до 87,06%. Після додавання тестів пройшло 42 тести з покриттям 100%, а навмисно неправильний тест дав результат 41 passed, 1 failed.

### Фінальний HTML-звіт покриття

Результат GitHub Actions від 23.12.2026 (coverage.py 7.18.0):

| Модуль | Інструкцій | Непокритих | Виключених | Гілок | Покриття |
| --- | ---: | ---: | ---: | ---: | ---: |
| `client.py` | 26 | 0 | 2 | 6 | 100% |
| `hard.py` | 50 | 0 | 2 | 2 | 100% |
| `protocol.py` | 38 | 0 | 0 | 14 | 100% |
| `web.py` | 49 | 0 | 3 | 16 | 100% |
| **Разом** | **163** | **0** | **7** | **38** | **100%** |

Покриття враховує інструкції та гілки; CLI-блоки запуску виключено з розрахунку. Покриття 100% не гарантує відсутності всіх дефектів.

### Посилання на запуски CI

- [Усі запуски GitHub Actions](https://github.com/Pinkng01/lab4-4k-WebProg/actions).
- Успішний запуск: RUN_SUCCESS_URL
- Падіння через недостатнє покриття: RUN_COVERAGE_URL
- Падіння через провалений тест: RUN_TEST_URL

## Docker та GHCR

Підтверджено завантаження образу `ghcr.io/pinkng01/lab4-4k-webprog:1.0.0` і його запуск в Ubuntu. Для локальної перевірки використано порт хоста 8021, оскільки 8000 був зайнятий:

```bash
sudo docker pull ghcr.io/pinkng01/lab4-4k-webprog:1.0.0
sudo docker run --rm -p 127.0.0.1:8021:8000 ghcr.io/pinkng01/lab4-4k-webprog:1.0.0
```

В іншому терміналі:

```bash
sudo docker ps
curl http://127.0.0.1:8021/health
curl http://127.0.0.1:8021/
```

Фактична відповідь `/health`: `{"status": "ok"}`. Кореневий маршрут повернув повідомлення `TCP file transfer API`. Сервер Gunicorn 23.0.0 запущено успішно.

Пакет доступний через розділ Packages репозиторію: [lab4-4k-WebProg](https://github.com/Pinkng01/lab4-4k-WebProg). Ім'я образу — `ghcr.io/pinkng01/lab4-4k-webprog`, теги для демонстрації — `latest` та `1.0.0`.

## Захист гілки main

Для `main` передбачено обов'язковий pull request і перевірку `Tests & coverage`, актуальність гілки перед злиттям, заборону обходу правила, force push та видалення гілки. Налаштування доступні у Settings → Branches.

## Висновок

Реалізовано модульне тестування та автоматизований CI для наявного TCP-застосунку, доповненого HTTP API. Досягнуто 100% покриття вимірюваних інструкцій і гілок. Продемонстровано успішний та два неуспішні сценарії CI, відновлення працездатності, збирання та запуск опублікованого Docker-образу. Обидва завдання реалізовано в одному репозиторії.

## Підготовка до захисту

Показати клас `FileProtocol` і його тести, HTML-звіт, три запуски CI, PR #1, артефакти, пакет GHCR, відповідь `/health` і правило захисту `main`. Пояснити, що pytest перевіряє поведінку програми, coverage вимірює виконаний код, а `needs: test` не дозволяє запустити Docker job після провалених перевірок.

Джерела: методичні матеріали «Unit-тестування програм» та «CI з GitHub Actions»; [pytest](https://docs.pytest.org/), [pytest-cov](https://pytest-cov.readthedocs.io/), [GitHub Actions](https://docs.github.com/actions), [Docker Buildx](https://github.com/docker/build-push-action).
