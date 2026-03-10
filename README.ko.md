# run-shell-mcp

`run-scripts/` 에 저장된 셸 스크립트를 MCP 도구로 노출하는 FastMCP 서버입니다.

English: [README.md](README.md)

## 구성

- `run-scripts/*.sh`: 미리 준비된 실행 가능한 셸 스크립트
- `run-descriptions/*.txt`: 스크립트 파일명과 매칭되는 도구 설명 파일
- `run-logs/*.log`: 실행 로그
- `run-logs/*.state.yml`: 스크립트별 쿨다운 상태 파일
- `logs/*.log`: MCP 서버 프로세스 로그

## 설명 파일 형식

`run-descriptions/hello.txt`

```text
호스트, 현재 시간, 그리고 최대 9개의 파싱된 인자를 출력합니다.
Args: raw arguments
```

`Args:` 는 선택 사항입니다. 이 줄이 있으면 MCP 도구는 하나의 raw 문자열을 입력으로 받고, 내부에서 `shlex.split()` 으로 토큰화합니다.

## 로컬 개발

WSL 또는 Linux에서 Python 3.12를 사용합니다.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e .
./start-mcp.sh
```

## 실행 로그 상태 파일

`run-logs/` 디렉토리에는 실행 로그와 쿨다운 처리에 사용하는 스크립트별 상태 파일이 함께 저장됩니다.

예시 상태 파일:

`run-logs/hello.state.yml`

```yaml
last_run_at: 2026-03-10T07:54:11.123456+00:00
cooldown_seconds: 30
last_log_path: /opt/run-shell-mcp/run-logs/hello_20260310_075411.log
last_exit_code: 0
```

항목 설명:

- `last_run_at`: 가장 최근 실행이 완료된 시각
- `cooldown_seconds`: 이전 결과를 재사용하는 쿨다운 시간
- `last_log_path`: 가장 최근 실행 로그 파일 경로
- `last_exit_code`: 가장 최근 스크립트 실행의 종료 코드

직접 수정해도 비교적 안전한 항목:

- `cooldown_seconds`: 특정 스크립트의 쿨다운 시간을 늘리거나 줄일 때
- `last_run_at`: 다음 호출에서 쿨다운을 우회하도록 강제로 조정할 때

보통은 수정하지 않는 것이 좋은 항목:

- `last_log_path`: 서버가 만든 실제 로그 파일을 가리켜야 합니다
- `last_exit_code`: 참고용 값이며 보통 수정할 필요가 없습니다

특정 스크립트의 쿨다운을 즉시 무효화하려면 `.state.yml` 파일을 삭제하거나 `last_run_at` 을 더 과거 시각으로 바꾸면 됩니다.

## 인터넷이 차단된 Linux 서버로 복사하기

인터넷이 차단된 Linux 서버로 이 프로젝트를 복사할 때는 로컬 캐시, Git 메타데이터, 테스트 파일, 런타임 로그를 같이 옮길 필요가 없는 경우가 많습니다.

`rsync` 를 사용할 수 있다면 `deploy-exclude.rsync.txt` 를 사용합니다.

```bash
rsync -av --exclude-from=deploy-exclude.rsync.txt ./ user@server:/opt/run-shell-mcp/
```

`rsync` 를 사용할 수 없다면 `tar` 전용 제외 파일을 사용합니다. `tar` 는 디렉토리 패턴 끝의 `/` 를 안정적으로 처리하지 못할 수 있습니다.

```bash
tar -czf run-shell-mcp.tar.gz -X deploy-exclude.tar.txt .
```

그 다음 `run-shell-mcp.tar.gz` 를 오프라인 서버로 복사해서 풀어줍니다.

```bash
mkdir -p /opt/run-shell-mcp
tar -xzf run-shell-mcp.tar.gz -C /opt/run-shell-mcp
```

복사 후 Linux 서버에서 권한을 일괄 정리하려면:

```bash
find . -type d -exec chmod 775 {} \;
find . -type f ! -name '*.sh' -exec chmod 664 {} \;
find . -type f -name '*.sh' -exec chmod 754 {} \;
```

주요 제외 항목:

- `.git/`: 로컬 Git 메타데이터
- `.gitattributes`, `.gitignore`: 로컬 개발용 Git 설정 파일
- `.venv/`, `venv/`, `env/`, `ENV/`: 로컬 가상환경
- `__pycache__/`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`: Python 및 도구 캐시
- `logs/*.log`, `run-logs/*.log`, `run-logs/*.state.yml`: 생성된 런타임 파일
- `tests/`: 서버에서 MCP 서비스만 실행할 경우 선택적으로 제외 가능

복사 대상에 포함해야 하는 항목:

- `src/`
- `run-scripts/`
- `run-descriptions/`
- `start-mcp.sh`
- `stop-mcp.sh`
- `pyproject.toml`

## 내부망 접속용 기본값

- 전송 방식: `streamable-http`
- 바인드 주소: `0.0.0.0`
- 포트: `39000`
- MCP 엔드포인트 경로: `/mcp`
- 허용 Host 헤더: `*` (`*:*` 로 정규화)
- 허용 Origin: `*` (`http://*:*`, `https://*:*` 로 정규화)
- DNS rebinding protection: 내부망 사용을 위해 기본적으로 비활성화

예시:

```bash
PYTHON_BIN_DIR=/opt/python/bin PYTHON_CMD=python3 ./start-mcp.sh
```

모든 Host 헤더를 허용하지 않고 제한하고 싶다면 `MCP_ALLOWED_HOSTS` 에 `localhost,127.0.0.1,192.168.0.10` 같은 콤마 구분 목록을 지정하면 됩니다.
Origin 제한이 필요하면 `MCP_ALLOWED_ORIGINS` 도 함께 설정할 수 있습니다.
DNS rebinding protection을 다시 켜려면 `MCP_DISABLE_DNS_REBINDING_PROTECTION=false` 로 설정하면 됩니다.

주의:

- `0.0.0.0` 은 바인드 주소이지, 클라이언트가 접속할 호스트명이 아닙니다
- 내부망 클라이언트에서 Host 헤더 검증 문제를 피하려면 실제 서버 IP를 `MCP_LISTEN_ADDRESS` 로 주는 편이 좋습니다
- `MCP_LISTEN_ADDRESS=0.0.0.0` 을 유지할 경우, 출력되는 endpoint를 실제 서버 IP로 보이게 하려면 `MCP_PUBLIC_HOST` 를 설정하세요

권장 내부망 실행 예시:

```bash
PYTHON_BIN_DIR=/opt/python/bin \
PYTHON_CMD=python3 \
MCP_LISTEN_ADDRESS=192.168.0.10 \
MCP_PUBLIC_HOST=192.168.0.10 \
MCP_ALLOWED_HOSTS='*' \
MCP_ALLOWED_ORIGINS='*' \
MCP_DISABLE_DNS_REBINDING_PROTECTION=true \
./start-mcp.sh
```
