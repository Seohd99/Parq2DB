[English](README.md) | 한국어

# Parq2DB

[![CI](https://github.com/Seohd99/Parq2DB/actions/workflows/ci.yml/badge.svg)](https://github.com/Seohd99/Parq2DB/actions/workflows/ci.yml)

## 언제 사용하나요?

- Parquet 파일을 Oracle, PostgreSQL, MySQL 테이블로 옮기고 싶을 때
- Parquet 타입을 직접 매핑하지 않고 SQL `CREATE TABLE` 문을 만들고 싶을 때
- 중첩 구조(struct/list/map)가 있는 Parquet 데이터를 관계형 테이블에 적재하고 싶을 때
- 별도 데이터 플랫폼 없이 로컬에서 Parquet 파일을 살펴보고 싶을 때

## 개요

Parq2DB는 Parquet 파일 하나를 로컬 웹 화면에서 살펴보고 Oracle(12.2+, 19c 기준 설계), MySQL 8+, PostgreSQL 16+용 DDL을 만드는 도구입니다. DB 설정이 있으면 연결 테스트, 테이블 생성, 배치 INSERT와 적재 후 행 수 대조까지 할 수 있습니다. FastAPI와 빌드 체인 없는 바닐라 JavaScript로 동작합니다. 웹 화면은 시스템 라이트/다크 설정을 따르며 테마를 전환하고 저장할 수 있습니다.

현재 아키텍처와 설계 제약은 [설계 문서](docs/DESIGN.md)를 참고하세요.

기본 서버 주소는 `http://127.0.0.1:8765`입니다. DB 프로필이 없거나 설정이 완전하지 않으면 조회와 DDL만 가능한 오프라인 모드로 실행됩니다.

## ParqBridge에서 업그레이드

0.4.0부터 프로젝트 이름은 Parq2DB, 패키지와 CLI 명령은 `parq2db`입니다. 저장소를 업데이트한 뒤 `uv run --no-dev parq2db`를 실행하면 editable 설치가 갱신됩니다.

기존 `config/parqbridge.toml`, `config/parqbridge.local.toml`은 각각 `config/parq2db.toml`, `config/parq2db.local.toml`로 이름을 바꾸세요. `PARQBRIDGE_CONFIG`, `PARQBRIDGE_LANG`, `PARQBRIDGE_BIND_HOST`를 사용했다면 해당 `PARQ2DB_*` 이름으로 변경하세요. 프로필의 `password_env`는 임의의 환경변수 이름을 지정하는 설정이므로 기존 비밀번호 환경변수는 그대로 사용할 수 있습니다. 브라우저 언어·테마·작업 탭 설정은 새 `parq2db.*` 저장 키를 사용하며 기본값에서 시작합니다. 기존 업로드 파일과 DB 테이블은 그대로 유지됩니다.

## 스크린샷

예제 데이터: struct·list 컬럼이 있는 2,500행짜리 생성 파일 `orders.parquet`. DB 상태와 INSERT 스크린샷의 Oracle 테이블 `PB_TEST_ORDERS`는 가상 데모 메타데이터를 사용했으며, 실제 DB 연결이나 적재는 수행하지 않았습니다.

| 파일 선택 | 파일 살펴보기: 스키마·통계 |
|---|---|
| ![파일 선택과 DB 상태](docs/screenshots/v0.4.0/ko-select.png) | ![작업 탭, 파일 개요, 컬럼 통계, 스키마 트리](docs/screenshots/v0.4.0/ko-inspect.png) |
| **기존 테이블에 INSERT: 테이블 검색** | **기존 테이블에 INSERT: 컬럼 대응** |
| ![입력할 때마다 걸러지는 테이블 목록](docs/screenshots/v0.4.0/ko-insert-search.png) | ![이름으로 맞춘 파일 컬럼과 테이블 컬럼](docs/screenshots/v0.4.0/ko-insert.png) |
| **데이터 미리보기** | **새 테이블 만들기: DDL (PostgreSQL, 자식 테이블)** |
| ![페이지 단위 데이터 미리보기](docs/screenshots/v0.4.0/ko-preview.png) | ![생성된 DDL](docs/screenshots/v0.4.0/ko-ddl.png) |

## 요구사항

- Windows 10/11에서 데스크톱 사용 검증, Windows·Ubuntu에서 자동 테스트 실행
- Python 3.14 (없으면 uv가 자동으로 설치)
- 프로젝트 전용 `.venv`
- `pyproject.toml`에 고정하고 `uv.lock`으로 잠근 의존성
- DB 적재를 쓸 때는 Oracle 12.2+, MySQL 8+, PostgreSQL 16+ 중 하나의 접속 정보

Ubuntu 자동 테스트 결과는 CI에서 확인할 수 있습니다. Linux 데스크톱 브라우저 사용과 macOS 실행은 검증하지 않았습니다.

## 설치

### 권장: uv

[uv](https://docs.astral.sh/uv/)는 Python 3.14, 프로젝트 `.venv`, 잠금 파일에 기록된 의존성을 한 번에 준비합니다. [설치 안내](https://docs.astral.sh/uv/getting-started/installation/)에 따라 uv를 한 번 설치합니다. 예:

PowerShell:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

macOS/Linux (bash):

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

저장소를 받은 뒤 저장소 루트에서 앱을 실행합니다.

```bash
git clone "https://github.com/Seohd99/Parq2DB.git"
cd Parq2DB
uv run --no-dev parq2db
```

처음 실행하면 uv가 `.python-version`에 맞는 인터프리터가 없을 때 Python 3.14를 내려받고, `.venv`를 만들고, `uv.lock`에 기록된 버전을 설치한 뒤 `127.0.0.1:8765`에서 웹 서버를 시작합니다. 이후 실행은 같은 환경을 재사용합니다. `--no-dev`는 테스트 전용 패키지를 제외합니다. 실행에 설정 파일은 필요하지 않습니다. 로컬 폴더와 DB 설정은 [설정](#설정)을 참고합니다.

단위 테스트를 실행할 때는 `dev` 의존성 그룹이 설치되도록 `--no-dev`를 빼고 실행합니다.

```bash
uv run pytest -q -rs
```

uv는 Parq2DB를 editable 모드로 설치하므로 설정과 업로드 파일은 계속 저장소의 `config/`, `workspace/` 폴더를 기준으로 찾습니다. `--no-editable`은 사용하지 않습니다.

### 대안: pip

Python 3.14를 직접 관리한다면 pip로 가상환경과 의존성을 준비할 수 있습니다. `requirements.txt`는 `uv.lock`에서 생성되며 테스트 패키지도 포함합니다.

PowerShell:

```powershell
git clone "https://github.com/Seohd99/Parq2DB.git"
Set-Location Parq2DB
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

macOS/Linux (bash):

```bash
git clone "https://github.com/Seohd99/Parq2DB.git"
cd Parq2DB
python3.14 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
```

pip로 만든 환경의 설치 확인과 단위 테스트는 저장소 루트에서 실행합니다.

PowerShell:

```powershell
$python = ".\.venv\Scripts\python.exe"
& $python -c "import fastapi, pyarrow, duckdb, oracledb, pymysql, psycopg; print('dependencies ready')"
& $python -m pytest -q -rs
```

macOS/Linux (bash):

```bash
.venv/bin/python -c 'import fastapi, pyarrow, duckdb, oracledb, pymysql, psycopg; print("dependencies ready")'
.venv/bin/python -m pytest -q -rs
```

## 설정

설정 파일은 선택 사항입니다. 설정 파일이 없으면 기본값으로 실행되며, 모든 DB는 오프라인 상태이고, 업로드한 Parquet 파일의 분석과 DDL 생성은 사용할 수 있습니다. 허용 루트가 없으므로 로컬 경로 선택은 사용할 수 없습니다.

로컬 파일을 선택하거나 DB를 설정하려면 예시 파일을 복사해 로컬 설정을 만듭니다. 실제 설정 파일은 gitignore 대상입니다.

```powershell
Copy-Item config\parq2db.example.toml config\parq2db.toml
```

macOS/Linux (bash):

```bash
cp config/parq2db.example.toml config/parq2db.toml
```

Parquet 로컬 경로를 선택하려면 `[server]`에 파일이 들어 있는 폴더를 허용 루트로 지정합니다. 앱은 이 루트 안의 경로만 보여 주며 선택 파일은 복사하거나 수정하지 않습니다.

```toml
[server]
host = "127.0.0.1"
port = 8765
upload_max_mb = 2048
allowed_roots = ["D:\\data"]
# macOS/Linux 예: allowed_roots = ["/home/me/data"]

[load]
batch_size = 10000
child_max_depth = 3

[updates]
check = true  # false로 바꾸면 GitHub 릴리스 확인을 끕니다.
```

DB를 사용할 때는 실제 값으로 해당 섹션을 채웁니다. 비밀번호는 `password_env`가 가리키는 환경변수에 두는 방식을 권장합니다.

```toml
[db.oracle]
host = "db.example.local"
port = 1521
service_name = "ORCLPDB1"
user = "parq2db_user"
password_env = "PARQ2DB_ORACLE_PASSWORD"

[db.mysql]
host = "db.example.local"
port = 3306
database = "parq2db"
user = "parq2db_user"
password_env = "PARQ2DB_MYSQL_PASSWORD"

[db.postgres]
host = "db.example.local"
port = 5432                    # 기본값 5432
database = "parq2db"
schema = "public"              # 선택 사항
user = "parq2db_user"
password_env = "PARQ2DB_POSTGRES_PASSWORD"
```

현재 셸 세션에 환경변수를 설정하는 예입니다. 비밀번호를 명령줄 기록에 직접 입력하지 않도록 프롬프트에서 읽습니다.

PowerShell:

```powershell
$secure = Read-Host "Oracle password" -AsSecureString
$env:PARQ2DB_ORACLE_PASSWORD = [System.Net.NetworkCredential]::new("", $secure).Password
```

macOS/Linux (bash):

```bash
read -r -s -p "Oracle password: " PARQ2DB_ORACLE_PASSWORD
printf '\n'
export PARQ2DB_ORACLE_PASSWORD
```

MySQL은 `PARQ2DB_MYSQL_PASSWORD`, PostgreSQL은 `PARQ2DB_POSTGRES_PASSWORD`를 같은 방식으로 설정합니다. 환경변수 대신 비밀번호를 파일에 둘 경우 `config/parq2db.local.toml`의 해당 `[db.<kind>]` 섹션에 `password = "..."`를 둡니다. 이 파일도 gitignore 대상입니다. 주 설정 `parq2db.toml`의 `password`는 무시되고 경고가 표시됩니다.

다른 설정 파일을 사용하려면 서버를 실행하기 전에 환경변수를 지정합니다.

```powershell
$env:PARQ2DB_CONFIG = "C:\path\to\parq2db.toml"
```

macOS/Linux (bash):

```bash
export PARQ2DB_CONFIG="/path/to/parq2db.toml"
```

`config/parq2db.local.toml`은 기본 설정 파일 위에 병합됩니다. DB 섹션이 없거나 필수 값 또는 비밀번호가 빠져 있으면 해당 DB만 오프라인 상태가 되고, 화면에 사유와 설정 안내가 나타납니다.

## 실행

설정의 host/port로 실행합니다. 기본값은 `127.0.0.1:8765`입니다.

uv:

```bash
uv run --no-dev parq2db
```

pip로 만든 환경, PowerShell:

```powershell
.\.venv\Scripts\python.exe -m app
.\.venv\Scripts\python.exe -m uvicorn app.main:app
```

macOS/Linux (bash):

```bash
.venv/bin/python -m app
.venv/bin/python -m uvicorn app.main:app
```

Uvicorn 직접 실행 명령은 Uvicorn 기본 주소인 `127.0.0.1:8000`을 사용합니다.

브라우저에서 서버 주소를 열고 언어 선택기에서 언어를 고릅니다. 저장된 선택이 있으면 우선 사용하고, 없으면 브라우저 언어 목록에서 처음 지원되는 언어를 선택하며 지원 언어가 없으면 영어를 사용합니다. 언어 선택기와 브라우저 언어 매칭은 `app/i18n/`의 카탈로그를 사용합니다. 선택한 값은 브라우저 `localStorage`에 저장됩니다.

### 언어 추가

`app/i18n/<코드>.json`을 추가하고 기존 카탈로그와 같은 메시지 키·자리표시자를 넣은 뒤 `"meta": {"native_name": "日本語"}`처럼 해당 언어의 이름을 지정합니다. 웹 언어 선택기, 브라우저 언어 매칭, CLI `--lang` 선택지는 파일명에서 카탈로그를 자동으로 찾습니다. 테스트를 실행해 키와 자리표시자가 일치하는지 확인합니다.

## CLI

하위 명령 없이 `python -m app` 또는 `parq2db`를 실행하면 웹 서버가 시작됩니다. 명령줄 작업은 `.venv`의 Python 또는 `uv run --no-dev parq2db <명령>`으로 실행하며, 입력 Parquet 경로는 설정의 `[server].allowed_roots` 안에 있어야 합니다. 파일은 원래 위치에서 읽기 전용으로 열립니다.

uv:

```bash
uv run --no-dev parq2db --help
uv run --no-dev parq2db inspect "D:\data\part.parquet"
uv run --no-dev parq2db ddl "D:\data\part.parquet" --dialect oracle --mode none --table PB_TEST_PART -o part.sql
```

아래 예시는 pip로 만든 환경 기준이며, 각 `-m app` 형식은 `uv run --no-dev parq2db`로도 실행할 수 있습니다.

PowerShell:

```powershell
$python = ".\.venv\Scripts\python.exe"
& $python -m app --help
& $python -m app inspect "D:\data\part.parquet"
& $python -m app inspect "D:\data\part.parquet" --json
& $python -m app preview "D:\data\part.parquet" --offset 100 --limit 25
& $python -m app preview "D:\data\part.parquet" --json
& $python -m app ddl "D:\data\part.parquet" --dialect oracle --mode none --table PB_TEST_PART -o part.sql
& $python -m app load "D:\data\part.parquet" --dialect mysql --table PB_TEST_PART --batch-size 1000
& $python -m app load "D:\data\2025.parquet" --dialect mysql --table PB_TEST_PART --column id --column name --insert-only
& $python -m app config check
```

macOS/Linux (bash):

```bash
python=.venv/bin/python
"$python" -m app --help
"$python" -m app inspect "/home/me/data/part.parquet"
"$python" -m app inspect "/home/me/data/part.parquet" --json
"$python" -m app preview "/home/me/data/part.parquet" --offset 100 --limit 25
"$python" -m app preview "/home/me/data/part.parquet" --json
"$python" -m app ddl "/home/me/data/part.parquet" --dialect oracle --mode none --table PB_TEST_PART -o part.sql
"$python" -m app load "/home/me/data/part.parquet" --dialect mysql --table PB_TEST_PART --batch-size 1000
"$python" -m app load "/home/me/data/2025.parquet" --dialect mysql --table PB_TEST_PART --column id --column name --insert-only
"$python" -m app config check
```

`ddl`과 `load`의 dialect 선택지는 현재 지원 방언에서 가져옵니다. `--lang <코드>`는 각 명령 뒤에 붙여 `app/i18n/` 카탈로그 중 출력 언어를 고르며 기본값보다 우선합니다. 지정하지 않으면 `PARQ2DB_LANG`, `LC_ALL`, `LC_MESSAGES`, `LANG` 순으로 확인하고, Windows에서는 시스템 로캘과 UI 언어도 확인합니다. 지원되는 로캘은 해당 카탈로그를 사용하고, 지원하지 않거나 찾을 수 없는 언어는 영어로 처리합니다. `load`의 `truncate` 또는 `drop_create`는 대상 부모 테이블명과 같은 `--confirm-table` 값이 필요하며, Ctrl+C는 배치 경계에서 적재를 취소하고 이미 커밋된 행을 결과에 표시합니다. 종료 코드는 성공 `0`, 실패 `1`, 확인 거부 `2`, 취소 `130`입니다. DB 비밀번호는 CLI 인자로 받지 않으며 기존 `password_env` 또는 `config/parq2db.local.toml` 설정을 사용합니다.

`ddl -o`는 입력 Parquet 또는 Parquet 파일을 출력 대상으로 거부합니다. 기존 출력 파일을 바꾸려면 `--force`를 지정하세요. `ddl`과 `load`는 `--length-scan full|sample`로 길이 측정 범위를 선택할 수 있고 기본값은 `full`입니다. `--column NAME`을 반복해 지정하면 해당 최상위 컬럼만 포함하며, 지정하지 않으면 모든 컬럼을 포함합니다. `load --insert-only`는 `CREATE` 없이 기존 `--table`에 INSERT하며 파일 컬럼을 테이블 컬럼과 이름으로 맞춥니다. `--if-exists`, `--mode child|explode`, `--parent-key`, `--explode-column`과 함께 쓸 수 없습니다.

uv는 `parq2db` 명령을 자동으로 제공합니다. pip로 만든 환경에서는 의존성을 설치한 뒤 선택 사항으로 설치할 수 있습니다. 설정과 업로드 파일이 저장소 기준으로 유지되도록 editable(`-e`)로 설치해야 하며, editable이 아닌 `pip install .`은 지원하지 않습니다.

```powershell
.\.venv\Scripts\python.exe -m pip install -e .
```

## 사용 흐름

1. 업로드 탭에서 `.parquet`(또는 `.pq`, `.parq`) 파일을 선택하거나 끌어다 놓은 뒤 활성화된 **업로드하고 열기** 버튼을 누릅니다. 로컬 경로 탭에서는 허용된 폴더를 탐색합니다.
2. 작업 탭을 고릅니다. 선택한 탭은 이 브라우저에 기억됩니다.
   - **파일 살펴보기**: 메타데이터, 컬럼 통계, 스키마, flat/nested 분류와 행 페이지 미리보기를 확인합니다.
   - **기존 테이블에 INSERT**: 대상 DB와 테이블을 고르고(현재 스키마의 테이블 목록을 한 번 받아 두고 입력할 때마다 걸러 보여 줍니다) **테이블 확인**을 누른 뒤, 파일 컬럼과 테이블 컬럼의 대응을 확인하고 INSERT합니다. DDL을 만들지 않고 문자열 길이 측정도 기다리지 않습니다. [기존 테이블에 INSERT](#기존-테이블에-insert)를 참고하세요.
   - **새 테이블 만들기**: 펼치기 모드, 대상 DB, 테이블명과 컬럼 옵션을 선택해 DDL과 변환 결과 미리보기를 만듭니다. 기본값은 모든 최상위 컬럼이며, **컬럼** 목록에서 체크를 해제한 컬럼은 DDL, CREATE, INSERT에서 빠집니다. DDL을 복사하거나 `.sql`로 내려받고, DB가 온라인이면 아래 기존 테이블 정책으로 `CREATE + INSERT`를 실행합니다.
3. 진행률을 확인합니다. 완료 후 원본 또는 변환 예상 행 수와 DB 드라이버가 보고한 삽입 행 수를 비교합니다. `COUNT(*)`는 실행하지 않으므로 큰 테이블에서도 빠르고, 다른 세션이 같은 테이블에 동시에 써도 결과가 틀어지지 않습니다.

기본 테이블명은 선택한 DB의 이름 규칙을 따르며, 대상 DB를 바꾸면 자동으로 갱신됩니다. 직접 수정한 이름은 다른 파일을 선택할 때까지 유지됩니다.

주요 API는 `GET /api/status`, `GET /api/files/browse`, `POST /api/files/local`, `POST /api/files/upload`, `GET /api/files/{file_id}/inspect`, `GET /api/files/{file_id}/preview`, `GET /api/files/{file_id}/length-scan`, `POST /api/files/{file_id}/ddl`, `POST /api/files/{file_id}/load`, `POST /api/files/{file_id}/insert/check`, `POST /api/files/{file_id}/insert`, `GET /api/db/{dialect}/tables`, `POST /api/files/{file_id}/release`, `GET /api/jobs/{job_id}`입니다. 파일 핸들과 작업 상태는 프로세스 메모리에 있으므로 서버를 재시작하면 파일을 다시 선택해야 합니다. 로컬 경로로 선택한 파일은 release하면 핸들이 사라지며(업로드한 파일의 핸들은 삭제할 때까지 유지됩니다), 완료된 작업의 상태는 가장 최근 100개까지만 보관합니다. 선택을 release하거나 다른 파일을 골라도 이미 제출한 적재는 멈추지 않으며, 적재·INSERT 작업이 읽고 있는 업로드 파일은 삭제할 수 없습니다(`E_FILE_IN_USE`). Windows에서는 미리보기 같은 다른 요청이 파일을 열고 있는 동안 삭제하면 `E_FILE_BUSY`로 거절되며, 업로드는 그대로 선택 가능한 상태로 남으니 잠시 뒤 다시 시도하세요.

## 펼치기 모드

체크하지 않은 기본 상태는 `none`입니다. DDL 미리보기와 적재 계획은 같은 변환 계획을 사용합니다.

| 모드 | 동작 | 예 |
|---|---|---|
| `none` | list/struct/map을 JSON 값 하나로 보존합니다. Oracle은 `CLOB`, MySQL은 `JSON`, PostgreSQL은 `JSONB`를 사용합니다. | `authors: [{name: "Kim"}]` → `AUTHORS` JSON 컬럼 |
| `child` | struct 필드는 부모 컬럼으로 평탄화하고, list/map은 부모 키와 순번·값을 가진 자식 테이블로 만듭니다. 깊이 상한을 넘는 중첩은 JSON으로 둡니다. | `author.name` → `AUTHOR_NAME`; `tags: ["a", "b"]` → 부모 테이블과 `TABLE_TAGS` 자식 테이블의 `ORD`, 값 행 |
| `explode` | 선택한 최상위 list 하나를 행으로 전개합니다. 다른 중첩 컬럼은 JSON으로 둡니다. 기본값은 null/빈 배열의 부모 행을 유지하고 list 값은 `NULL`로 둡니다. | `tags: ["a", "b"]` → 태그마다 한 행 |

`child`에서는 사용자가 고른 최상위 scalar 컬럼을 부모 키로 쓸 수 있습니다. 선택하지 않으면 파일 행 번호 기반 `_PB_ROW_ID`를 생성합니다(Oracle 비인용 이름은 문자로 시작해야 하므로 `PB_ROW_ID`). 자동 생성 키는 파일마다 0부터 시작하므로, 자동 키를 쓰는 `append`는 대상 테이블이 비어 있을 때만 허용됩니다. 여러 파일을 이어 넣으려면 부모 키 컬럼을 선택하세요. 이름이 대소문자만 다른 struct 필드는 지원하지 않으며 `E_SCHEMA_NAME_COLLISION`으로 거부됩니다. `explode`는 list 컬럼 하나를 선택해야 하며, 미리보기에서 예상 행 수를 확인할 수 있습니다.

## 주요 타입 매핑

| Arrow 타입 | Oracle 12.2+ (19c 기준) | MySQL 8+ | PostgreSQL 16+ |
|---|---|---|---|
| int8 | `NUMBER(3)` | `TINYINT` | `SMALLINT` |
| int16 | `NUMBER(5)` | `SMALLINT` | `SMALLINT` |
| int32 | `NUMBER(10)` | `INT` | `INTEGER` |
| int64 | `NUMBER(19)` | `BIGINT` | `BIGINT` |
| uint8/16/32/64 | `NUMBER(3/5/10/20)` | `TINYINT` / `SMALLINT` / `INT` / `BIGINT` `UNSIGNED` | `SMALLINT` / `INTEGER` / `BIGINT` / `NUMERIC(20)` |
| float32 / float64 | `BINARY_FLOAT` / `BINARY_DOUBLE` | `FLOAT` / `DOUBLE` | `REAL` / `DOUBLE PRECISION` |
| decimal(p,s) | `NUMBER(p,s)`; precision 38 초과는 경고 후 문자 타입 | `DECIMAL(p,s)`; precision 65 초과 또는 scale 30 초과는 경고 후 문자 타입 | `NUMERIC(p,s)` |
| bool | `NUMBER(1)` | `TINYINT(1)` | `BOOLEAN` |
| string | `VARCHAR2(n CHAR)` 또는 `CLOB` | `VARCHAR(n)`, 길이에 따라 `TEXT` / `MEDIUMTEXT` / `LONGTEXT` | 표본 길이는 `VARCHAR(n)`, `max`/`lob`는 `TEXT` |
| date | `DATE` | `DATE` | `DATE` |
| time | `CLOB` (문자열 fallback) | `LONGTEXT` (문자열 fallback) | `TIME(p)`; 6자리 초과는 경고 |
| timestamp / timestamp with zone | `TIMESTAMP(p)` / `TIMESTAMP(p) WITH TIME ZONE` | `DATETIME(p)`; 시간대 값은 UTC 변환 경고 | `TIMESTAMP(p)` / `TIMESTAMPTZ(p)`; 6자리 초과는 경고 |
| binary | `RAW(n)` 또는 `BLOB` | `VARBINARY(n)` 또는 `LONGBLOB` | `BYTEA` |
| list/struct/map, `none` | `CLOB` (선택한 경우 `IS JSON` 검사 추가) | `JSON` | `JSONB` |

Oracle은 `timestamp[ns]`의 소수 초 9자리를 `TIMESTAMP(9)`와 `TIMESTAMP(9) WITH TIME ZONE`에 보존합니다. 해당 타입을 사용하는 기존 테이블에 INSERT할 때도 동일합니다. MySQL과 PostgreSQL은 소수 초의 앞 6자리만 저장하며 DDL 생성 시 정밀도 축소를 경고합니다. 원본에 시간대가 있는 타임스탬프는 UTC로 변환하며, MySQL은 UTC 시각을 시간대 정보가 없는 `DATETIME`에 저장합니다.

문자열·binary 타입 폭은 `sample`, `max`, `lob` 전략으로 정하고, 별도 `length_scan` 옵션은 길이를 재는 범위를 고릅니다. 기본 `full`은 최상위 문자열·binary 집계를 DuckDB(최대 4 스레드, 연결당 메모리 한도 2GB)로 계산하고, 중첩 list·struct·map 리프는 row group 단위 Arrow 배치(1,024행)를 최대 4개 worker로 읽습니다. 문자 수는 Unicode 코드포인트, 바이트 수는 UTF-8 길이로 계산하고 컬럼별 최댓값만 보관하므로 파일 전체를 메모리에 올리지 않습니다. `sample`은 파일 전체에서 고르게 고른 최대 4개 row group의 앞부분, 최대 512행만 측정하고 20% 여유를 둡니다. row group 내부 후반의 긴 값은 표본에서 빠질 수 있습니다.

웹에서 로컬 파일이나 업로드 파일을 선택하면 전체 측정이 백그라운드에서 시작됩니다. 측정 상태는 `GET /api/files/{file_id}/length-scan`으로 확인할 수 있습니다. 완료 전 `full` DDL 요청은 표본 추정 DDL과 진행 상태를 즉시 돌려주고, 측정이 끝나면 화면에서 확정 DDL을 자동으로 다시 불러옵니다. 적재는 작업 안에서 확정 측정이 끝날 때까지 기다리며, 그 측정값으로 화면의 확정 DDL과 같은 테이블 모델을 만듭니다. CLI에서는 동기식으로 측정합니다.

`full` 측정은 현재 파일의 최대값에 여유를 두지 않으므로, 다른 파일을 같은 테이블에 `append`할 때 더 긴 값이 들어오면 폭이 부족할 수 있습니다. 여러 파일을 이어 넣을 계획이면 `max` 또는 `lob`를 고려하세요. Oracle `max`는 `VARCHAR2(1000 CHAR)`를 기본 폭으로 쓰고 측정값이 1,000자를 넘거나 4,000바이트 한도를 넘으면 `CLOB`으로 올립니다. MySQL `max`는 측정값에 맞춰 `VARCHAR(16383)`, `TEXT`, `MEDIUMTEXT`, `LONGTEXT` 중 필요한 폭을 선택하며 테이블 행 크기 예산에 따라 추가 강등될 수 있습니다. PostgreSQL `max`와 `lob`는 길이 제한 없는 `TEXT`를 씁니다. Oracle `lob`는 `CLOB`, MySQL `lob`는 `LONGTEXT`입니다. 가변 길이 binary의 `max`는 Oracle `RAW(2000)`, MySQL `VARBINARY(65535)`를 쓰고, 측정값이 더 길면 `BLOB` / `LONGBLOB`으로 올립니다. PostgreSQL은 항상 `BYTEA`입니다.

## 컬럼 선택

체크를 해제한 컬럼은 DDL, 생성되는 테이블, INSERT되는 행에서 모두 빠집니다. Parquet은 컬럼별로 따로 저장되므로 적재할 때도 파일에서 선택한 컬럼만 읽습니다. `child`의 부모 키와 `explode` 컬럼은 반드시 선택해야 합니다. `child` 모드에서 list나 map 컬럼을 빼면 그 자식 테이블도 만들지 않습니다. API는 `columns`에 최상위 컬럼 이름 목록을 받으며, 생략하거나 `null`이면 모든 컬럼을 포함합니다.

## 기존 테이블에 INSERT

**기존 테이블에 INSERT** 탭(API `POST /api/files/{file_id}/insert`, CLI `load --insert-only`)은 1년치 데이터를 추가하는 경우처럼, 이미 있는 테이블에 파일의 행을 더할 때 씁니다. `CREATE`, `TRUNCATE`, `DROP`은 실행하지 않으며, 테이블이 컬럼 타입을 이미 정하고 있으므로 문자열 길이 측정을 기다리지 않습니다.

- 테이블은 프로필의 현재 Oracle 스키마, MySQL 데이터베이스, PostgreSQL 스키마에서 대소문자를 무시하고 찾으며, 정확히 같은 이름이 우선합니다. 없으면 `E_INSERT_TABLE_MISSING`, 정확한 이름 없이 대소문자만 다른 테이블이 여러 개면 `E_INSERT_TABLE_AMBIGUOUS`를 반환합니다.
- 파일의 최상위 컬럼은 테이블 컬럼과 이름으로 맞추며, 정확히 같은 이름을 먼저 찾고 그다음 대소문자를 무시합니다. 중첩 값은 JSON 텍스트로 넣습니다. 계산(virtual/generated) 컬럼은 대응하지 않습니다.
- `POST /api/files/{file_id}/insert/check`에 `{"dialect", "table_name"}`를 보내면 테이블의 모든 컬럼과 타입, 대응한 파일 컬럼, 기본값 없는 `NOT NULL` 여부, 그리고 테이블에 없는 파일 컬럼(`W_INSERT_FILE_COLUMNS_SKIPPED`)을 반환합니다. 대응한 컬럼의 체크를 해제하거나 `columns`에 대응한 파일 컬럼 이름 일부를 보내면, 빠진 테이블 컬럼은 기본값이나 `NULL`이 됩니다.
- 기본값 없는 `NOT NULL` 컬럼에 파일 값이 없으면 트리거가 채울 수도 있으므로 오류 대신 `W_INSERT_REQUIRED_COLUMNS` 경고를 냅니다. 채워지지 않으면 DB가 첫 배치를 거부합니다.
- 값은 DB가 기존 컬럼 타입으로 변환하므로, 컬럼보다 긴 문자열처럼 맞지 않는 값이 있으면 해당 배치가 실패하고 위치가 표시됩니다.

`POST /api/files/{file_id}/load`는 더 이상 `existing_policy: "insert_only"`를 받지 않으므로 위 INSERT API를 쓰세요. 부모/자식 테이블 묶음에 이어 넣으려면 **새 테이블 만들기**에서 `append` 정책을 사용하세요.

## 기존 테이블 정책

`CREATE + INSERT` 전에 정책을 고릅니다.

- `fail`: 같은 이름의 테이블이 있으면 작업을 거부합니다. 기본값입니다.
- `append`: 기존 테이블 컬럼 집합이 계획과 맞을 때 행을 추가합니다. `child`의 자동 생성 키를 쓰면 모든 대상 테이블이 비어 있어야 합니다.
- `truncate`: 확인된 대상 테이블을 비우고 적재합니다.
- `drop_create`: 확인된 테이블을 삭제한 뒤 다시 만듭니다.

`truncate`와 `drop_create`는 대화상자에서 부모 테이블명을 정확히 다시 입력해야 합니다. child 모드에서는 영향을 받는 부모·자식 테이블 목록도 표시됩니다.

## 테스트와 골든 파일

전체 테스트를 실행합니다.

uv:

```bash
uv run pytest -q -rs
```

pip로 만든 환경, PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pytest -q -rs
```

macOS/Linux (bash):

```bash
.venv/bin/python -m pytest -q -rs
```

### 지속적 통합(CI)

[GitHub Actions](https://github.com/Seohd99/Parq2DB/actions/workflows/ci.yml)는 `main` push, pull request, 수동 실행에서 동작합니다. Python 3.14와 커밋된 `uv.lock`으로 Windows·Ubuntu 단위 테스트를 실행합니다. 별도 Ubuntu 작업에서는 일회용 PostgreSQL 16.15, MySQL 8.4.11, Oracle Free 23.26.3 서비스 컨테이너를 띄웁니다. Actions는 커밋 SHA, 컨테이너 이미지는 digest로 고정합니다.

각 DB에서 통합 테스트 9개를 실행합니다. 테이블 생성·적재·행 수와 한글 및 나노초 타임스탬프 왕복, 기본값·계산 컬럼이 있는 기존 테이블 INSERT, JSON·자식 테이블·행 전개 모드, 두 부모 키 방식의 append 정책, 배치 커밋 후 취소, 대소문자가 다른 컬럼 값 보존을 검증합니다. 테스트 테이블은 모두 `PB_TEST_` 접두사를 쓰고 정리합니다. CI에서는 DB 프로필이 없으면 skip 대신 실패하며, 실행별 artifact에서 JUnit 보고서를 내려받을 수 있습니다.

Oracle 작업은 위 Free 컨테이너 버전을 검증하며 모든 Oracle 12.2/19c 설치 환경의 호환성을 증명하지는 않습니다. 배지를 누르면 실패와 재실행을 포함한 실제 결과를 확인할 수 있습니다.

전용 로컬 테스트 프로필을 명시하고 실행을 필수로 하려면:

```bash
uv run pytest tests/integration -m postgres --db-config=/path/to/test.toml --require-db -q -rs
```

명시한 TOML은 `password_env`를 사용하는 일반 프로필 형식이며 `config/parq2db.local.toml`과 섞이지 않습니다. CI는 `tools/ci_database_config.py`로 runner 임시 폴더에 프로필을 생성하고, 일회용 컨테이너에만 공개된 테스트 비밀번호를 사용합니다.

### 의존성 변경

의존성 버전의 단일 원천은 `pyproject.toml`입니다. 런타임 패키지는 `[project].dependencies`에, 테스트 패키지는 `dev` 의존성 그룹에 있습니다. 버전을 바꾼 뒤에는 잠금 파일과 pip용 requirements 파일을 다시 생성하고 전체 테스트를 실행합니다. `uv.lock`과 `requirements.txt`는 직접 수정하지 않습니다. 두 파일이 `pyproject.toml`과 어긋나면 `tests/test_packaging.py`가 실패합니다.

```bash
uv lock
uv export --format requirements-txt --no-hashes --no-emit-project -o requirements.txt
```

통합 테스트는 해당 DB 프로필이 온라인일 때만 실행됩니다. 설정이 없으면 `oracle`/`mysql`/`postgres` 마커 테스트가 사유와 함께 skip됩니다. DB를 사용하는 경우 테스트는 `PB_TEST_` 테이블만 만들고 정리합니다.

마커별 실행:

```powershell
.\.venv\Scripts\python.exe -m pytest -q -m oracle -rs
.\.venv\Scripts\python.exe -m pytest -q -m mysql -rs
.\.venv\Scripts\python.exe -m pytest -q -m postgres -rs
```

macOS/Linux (bash):

```bash
.venv/bin/python -m pytest -q -m oracle -rs
.venv/bin/python -m pytest -q -m mysql -rs
.venv/bin/python -m pytest -q -m postgres -rs
```

DDL 출력을 의도적으로 바꿨을 때만 골든 파일을 갱신합니다.

```powershell
@'
import os
import pytest
os.environ["UPDATE_GOLDEN"] = "1"
raise SystemExit(pytest.main(["-q", "tests/test_ddl.py"]))
'@ | .\.venv\Scripts\python.exe -
```

macOS/Linux (bash):

```bash
UPDATE_GOLDEN=1 .venv/bin/python -m pytest -q tests/test_ddl.py
```

갱신 후 `tests/golden/*.sql` 변경 내용을 살피고 전체 테스트를 다시 실행합니다.

## 대용량 측정

기존 1 GiB 이상 파일을 선택해 미리보기·inspect 응답 시간과 fake-driver 적재 RSS를 측정할 수 있습니다. 원본은 읽기 전용으로 열며 복사하거나 수정하지 않습니다. RSS는 Windows `GetProcessMemoryInfo`의 peak working set을 사용합니다.

아래 스크립트는 Win32 `GetProcessMemoryInfo` API를 사용하므로 Windows 전용입니다.

```powershell
.\.venv\Scripts\python.exe tools\measure_large_parquet.py "D:\data\large.parquet" --batch-sizes 1000,5000,10000
```

스크립트는 선택 파일의 크기, 행 수와 row group 수, API 첫 페이지와 90% 위치 OFFSET 페이지 시간, 배치 크기별 `execute_load` 시간과 RSS 증가량을 JSON으로 출력합니다. DB 드라이버 대신 삽입 행을 보관하지 않는 fake MySQL 연결을 사용하므로 실DB 적재 성능을 측정하지 않습니다.

## 플랫폼별 코드·검증 참고

- 데스크톱 앱 사용은 Windows 10/11에서 확인했습니다. CI는 Windows·Ubuntu 24.04에서 자동 테스트를 실행하며, Linux 데스크톱 브라우저 사용과 macOS 실행은 검증하지 않았습니다.
- `tools/measure_large_parquet.py`의 RSS 측정은 Windows `psapi.GetProcessMemoryInfo`를 사용합니다.
- 경로 검증은 플랫폼 경로 API를 사용하고, Windows junction API가 있는 경우 junction도 검사합니다. `tests/test_files.py`의 심볼릭 링크 탈출 테스트는 테스트 환경에서 링크 생성을 허용하지 않으면 skip합니다.
- 업로드 파일명 정리 과정은 Windows 백슬래시도 경로 구분자로 정규화합니다.

## 보안과 운영 주의

- 서버는 기본적으로 `127.0.0.1`에만 바인드합니다. 공유 네트워크에 공개하지 마세요.
- `Host` 헤더가 `127.0.0.1`, `localhost`, `::1`, 설정한 바인드 호스트, `[server].allowed_hosts`의 이름 중 하나가 아니면 `E_HOST_NOT_ALLOWED`로 거부합니다. DNS 리바인딩 페이지를 막기 위한 검사입니다. 상태 변경 요청의 `Origin`이 요청의 scheme, 호스트, 포트와 다르면(다른 사이트나 다른 로컬 포트의 페이지) `E_ORIGIN_NOT_ALLOWED`로 거부합니다. `parq2db serve --host`로 지정한 바인드 호스트는 그 실행에서 허용 이름에 추가됩니다. `0.0.0.0` 같은 와일드카드로 바인드하면 LAN 이름을 `server.allowed_hosts`에 적어야 하며, 이름 뒤에 쓴 포트는 무시됩니다.
- 원본 로컬 Parquet은 허용 루트 안에서 읽기 전용으로만 선택됩니다. 업로드 파일만 업로드 목록에서 삭제할 수 있습니다.
- `allowed_roots`는 필요한 폴더로 좁히세요. 경로 탈출과 허용 루트 밖을 가리키는 링크는 차단됩니다.
- 비밀번호는 환경변수 또는 gitignore된 `parq2db.local.toml`에 둡니다. 비밀번호와 DSN을 로그, 화면, 응답, 테스트 fixture에 기록하지 마세요.
- 서버를 재시작하면 메모리의 선택 파일 핸들과 작업 상태가 사라집니다. 브라우저를 닫아도 진행 중인 적재 작업은 중단되지 않습니다.
- 웹 화면을 열면 서버가 GitHub 릴리스 API(`api.github.com`)에 최신 Parq2DB 릴리스를 묻고, 더 새 버전이 있으면 우측 하단에 릴리스 노트 링크와 업데이트 방법을 알림으로 보여 줍니다. 요청에는 `Parq2DB/<버전>` User-Agent만 담기며 파일이나 DB 정보는 보내지 않습니다. 결과는 메모리에 하루(실패하면 한 시간) 보관하고, 네트워크가 끊겼거나 막혀 있으면 알림을 띄우지 않습니다. 자동으로 설치하지는 않습니다. `[updates] check = false`로 확인을 끌 수 있고, "다음 버전까지 숨기기"는 브라우저별로 기억합니다.

## 알려진 제한

- 이름이 대소문자만 다른 struct 필드는 미리보기와 계획 생성에서 거부됩니다. MySQL은 인용 이름 정책에서도 대소문자만 다른 컬럼명을 거부합니다.
- map 키를 wide 컬럼으로 펼치는 기능은 후속 과제입니다. 현재는 `none`의 JSON 또는 `child`의 map 자식 테이블을 사용합니다.
- `length_scan=sample`은 추정치이며 파일 전체 최댓값을 보장하지 않습니다. 표본 밖 긴 값이 의심되거나 적재 오류가 나면 `length_scan=full`로 다시 계획하세요. 전체 스캔의 정확한 최대 폭도 다른 파일의 `append` 값까지 보장하지는 않습니다.
- `LOAD DATA LOCAL INFILE` 경로는 비활성화되어 있습니다. 현재 MySQL 적재는 배치 `executemany`를 사용합니다. PostgreSQL 적재는 배치마다 `COPY ... FROM STDIN`을 사용하고, 행 수준 보안(RLS)이 켜진 테이블처럼 COPY를 거부하는 테이블에서는 `executemany`로 대체합니다.
- DB 실적은 드라이버, 네트워크, 스키마와 서버 설정에 따라 달라집니다. fake-driver 측정값은 실DB 적재 속도나 메모리를 뜻하지 않습니다.
- 화면의 파일 핸들 및 작업 이력은 프로세스 메모리에만 보관됩니다.

## 라이선스

[MIT](LICENSE)
