# Lab 4 — TCP File Transfer, Unit Tests & CI

[![CI](https://github.com/Pinkng01/lab4-4k-WebProg/actions/workflows/ci.yml/badge.svg)](https://github.com/Pinkng01/lab4-4k-WebProg/actions/workflows/ci.yml)

Мета: доповнити попередню лабораторну з передавання файлів модульними тестами на pytest, перевіркою покриття і CI-конвеєром, який збирає та публікує Docker-образ лише після успішних перевірок.

## Реалізація

- `client.py` — TCP-клієнт; передає 4-байтову довжину JSON-заголовка, заголовок і вміст файлу.
- `hard.py` — багатопотоковий TCP-сервер; записує повністю отримані файли до `~/Desktop` за замовчуванням.
- `protocol.py` — клас `FileProtocol`: `validate_metadata`, `encode_metadata`, `receive_exact`, `decode_metadata`. Для кожного методу є не менше двох тестів.
- `web.py` — HTTP API на WSGI: `GET /`, `GET /health`, `POST /api/metadata`. Використовує той самий клас протоколу; метадані перевіряються без завантаження файлів. `GET /api/stats` додається у демонстрації CI.
- `tests/` — тести клієнта, сервера, протоколу й HTTP API; реальна передача файла через loopback TCP.
- `.github/workflows/ci.yml` — jobs `test` і `docker`, поріг 90%, звіти HTML/XML/JUnit, кеші pip і Buildx.
- `demo/` — патчі для демонстрації падіння і відновлення CI (застосовувати у вказаній послідовності).

Сервер тепер слухає лише `127.0.0.1` за замовчуванням (навчальна локальна конфігурація), приймає фрагментовані заголовки та не зберігає неповні файли. Імена з роздільниками шляхів відхиляються. TCP-протокол не має автентифікації чи шифрування; не відкривайте його до недовірених мереж. HTTP API не є інтерфейсом завантаження файлів; Docker-образ запускає саме HTTP API.

## Запуск локально (Windows PowerShell)

Потрібен Python 3.12+ (у CI використовується 3.13). Віртуальне середовище не потребує активації:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest --cov --cov-report=term-missing --cov-report=html --cov-report=xml --junitxml=reports/junit.xml
.\.venv\Scripts\python.exe -m coverage report --fail-under=90
Start-Process htmlcov\index.html
```

Gunicorn використовується лише для Linux-контейнера. Для запуску HTTP API на Windows:

```powershell
.\.venv\Scripts\python.exe web.py
```

В іншому терміналі:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:8000/api/metadata -Method Post -ContentType application/json -Body '{"filename":"example.txt","filesize":12}'
```

Початковий TCP-обмін (два термінали, тестовий файл у поточній папці):

```powershell
python hard.py
```

```powershell
Set-Content -Path sample.txt -Value 'Test file'
python client.py sample.txt
```

## CI та демонстрація

На push до main, push тегу `v*`, PR у main і ручний запуск виконуються тести. Docker job залежить від `test`. Образ публікується в GHCR лише для push; PR та workflow_dispatch тільки збирають образ. Поріг визначає змінна `COVERAGE_MIN`. Звіти доступні в Actions → конкретний запуск → Artifacts → test-reports. Відкрити `htmlcov/index.html` після розпакування.

Після першого успішного push до main виконайте (PowerShell):

```powershell
git switch -c feature/file-stats
git apply demo/01-uncovered-route.patch
git add web.py
git commit -m "Add file statistics endpoint without tests"
git push -u origin feature/file-stats
```

Створіть pull request до main і дочекайтеся червоного запуску через покриття. Далі:

```powershell
git apply demo/02-cover-route.patch
git add tests/test_web.py
git commit -m "Cover file statistics endpoint with tests"
git push
```

Дочекайтеся зеленого запуску PR. Потім:

```powershell
git apply demo/03-failing-test.patch
git add tests/test_web.py
git commit -m "Demonstrate failing unit test"
git push
```

Дочекайтеся червоного запуску через провалений тест. Відновіть тест:

```powershell
git apply -R demo/03-failing-test.patch
git add tests/test_web.py
git commit -m "Restore correct test assertion"
git push
```

Після зеленого запуску злийте PR. Створіть тег після оновлення main:

```powershell
git switch main
git pull --ff-only origin main
git tag v1.0.0
git push origin v1.0.0
```

Перейдіть у Settings → Branches або Rules → правило для main → обов'язкова перевірка `Tests & coverage` (виберіть фактичну назву перевірки зі списку). Збережіть посилання на зелений запуск та обидва червоні запуски в Actions. За потреби додайте їх до README після фактичного виконання.

## Docker і GHCR

```powershell
docker build -t webprog-lab .
docker run --rm -p 127.0.0.1:8000:8000 webprog-lab
```

Після успішного CI та налаштування видимості пакета у GHCR:

```powershell
docker pull ghcr.io/pinkng01/lab4-4k-webprog:latest
docker run --rm -p 127.0.0.1:8000:8000 ghcr.io/pinkng01/lab4-4k-webprog:latest
```

В іншому терміналі: `Invoke-RestMethod http://127.0.0.1:8000/health`. Для приватного пакета потрібен вхід з дозволом read:packages або зміна видимості пакета на Public. Не зберігайте токени у репозиторії. Після релізу перевірте також тег `1.0.0`.

## Фактичні локальні результати

Python 3.13.5, pytest 9.0.2, pytest-cov 7.0.0, Linux. Покриття включає рядки та гілки чотирьох вихідних модулів; CLI-блоки запуску, які делегують до основних функцій, виключені. Тести і файли демонстрації не входять у вимірювання.

| Сценарій | Тести | Покриття | Поріг 90% |
| --- | --- | --- | --- |
| Базовий | 37 passed | 100% | пройдено |
| Новий маршрут без тестів | 37 passed | 87.06% | не пройдено |
| Маршрут покрито тестами | 42 passed | 100% | пройдено |
| Навмисний провал | 41 passed, 1 failed | — | job test провалено |

Це локальні результати. Збірка Docker, публікація GHCR та запуски GitHub Actions потребують перевірки у віддаленому репозиторії.

## Захист

Показати `FileProtocol`, по два або більше тестів для кожного методу, HTML-звіт, три сценарії Actions, артефакти, тег Docker-образу та `/health`. `needs: test` не дозволяє збирати образ при помилці тестів або покриття. `GITHUB_TOKEN` використовує права `contents: read` та `packages: write` у Docker job, окремі паролі не потрібні. Покриття 100% не гарантує відсутності всіх дефектів, але показує виконання вимірюваних рядків і гілок.

Джерела: методичні матеріали «Unit-тестування програм» і «CI з GitHub Actions»; [pytest](https://docs.pytest.org/), [pytest-cov](https://pytest-cov.readthedocs.io/), [GitHub Actions](https://docs.github.com/actions), [Docker Buildx](https://github.com/docker/build-push-action).
