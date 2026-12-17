"""Экспорт, проверка и восстановление дашборда Team B через API Superset."""

import argparse
import getpass
import http.cookiejar
import io
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile
from pathlib import Path, PurePosixPath

import yaml

NAME = "team28_taxi_dashboard"
SOURCE = "http://localhost:18088"
CHARTS = {
    "team28_total_trips",
    "team28_total_revenue",
    "team28_avg_distance",
    "team28_trips_by_hour",
    "team28_top_pickup_zones",
    "team28_passenger_distribution",
}


class Superset:
    def __init__(self, url, username):
        self.url = url.rstrip("/")
        address = urllib.parse.urlsplit(self.url)
        if address.scheme != "https" and not (
            address.scheme == "http"
            and address.hostname in {"localhost", "127.0.0.1", "::1"}
        ):
            raise ValueError("Используйте SSH-туннель или HTTPS.")
        if address.username or address.password or address.query or address.fragment:
            raise ValueError("Укажите обычный адрес Superset.")
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        )
        self.headers = {"Referer": self.url + "/"}
        password = os.environ.get("SUPERSET_PASSWORD") or getpass.getpass(
            f"Пароль Superset ({username}): "
        )
        auth = self.json(
            "/api/v1/security/login",
            {"username": username, "password": password, "provider": "db"},
        )
        self.headers["Authorization"] = f"Bearer {auth['access_token']}"

    def request(self, path, data=None, content_type=None):
        headers = self.headers.copy()
        if content_type:
            headers["Content-Type"] = content_type
        request = urllib.request.Request(self.url + path, data=data, headers=headers)
        with self.opener.open(request, timeout=60) as response:
            return response.read()

    def json(self, path, body=None):
        payload = None if body is None else json.dumps(body).encode()
        return json.loads(self.request(path, payload, "application/json"))

    def verify(self, dashboard_id):
        base = f"/api/v1/dashboard/{dashboard_id}"
        dashboard = self.json(base)["result"]
        if dashboard["dashboard_title"] != NAME:
            raise ValueError("Указанный id принадлежит другому дашборду.")
        if not dashboard["published"]:
            raise ValueError("Дашборд пока находится в Draft.")
        charts = self.json(base + "/charts")["result"]
        names = [chart["slice_name"] for chart in charts]
        if len(names) != len(CHARTS) or set(names) != CHARTS:
            raise ValueError("Список графиков отличается от ожидаемого.")
        print(f"{NAME}: Published, {len(names)} графиков")
        for name in sorted(names):
            print(" ", name)

    def export(self, dashboard_id, archive):
        self.verify(dashboard_id)
        query = urllib.parse.urlencode({"q": f"!({dashboard_id})"})
        content = self.request("/api/v1/dashboard/export/?" + query)
        validate_archive(content)
        # Не перезаписываем уже сохранённую копию.
        with archive.open("xb") as file:
            file.write(content)
        print(f"Экспорт сохранён в {archive}")

    def restore(self, archive, database_file):
        content = archive.read_bytes()
        validate_archive(content)
        csrf = self.json("/api/v1/security/csrf_token/")["result"]
        self.headers["X-CSRFToken"] = csrf
        fields = {"overwrite": "false"}
        if database_file:
            password = getpass.getpass("Пароль подключения к БД: ")
            fields["passwords"] = json.dumps({database_file: password})
        body, content_type = multipart(fields, content)
        result = json.loads(
            self.request("/api/v1/dashboard/import/", body, content_type)
        )
        print("Ответ импорта:", result.get("message", "OK"))
        if result.get("warnings"):
            print("Есть предупреждения. Проверьте дашборд в интерфейсе.")
        print(f"Откройте Dashboards и найдите {NAME}.")


def validate_archive(content):
    """Убеждаемся, что в архиве один наш дашборд и ровно шесть наших чартов."""
    dashboards = []
    charts = []
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        for name in archive.namelist():
            path = PurePosixPath(name)
            if path.suffix not in {".yaml", ".yml"}:
                continue
            if path.parent.name == "dashboards":
                item = yaml.safe_load(archive.read(name))
                dashboards.append(item["dashboard_title"])
            elif path.parent.name == "charts":
                item = yaml.safe_load(archive.read(name))
                charts.append(item["slice_name"])
    if dashboards != [NAME] or len(charts) != len(CHARTS) or set(charts) != CHARTS:
        raise ValueError("В ZIP должен быть один дашборд Team B и шесть его графиков.")


def multipart(fields, content):
    """Форма загрузки ZIP для /api/v1/dashboard/import/."""
    boundary = uuid.uuid4().hex
    parts = []
    for name, value in fields.items():
        parts.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n'
            f"{value}\r\n".encode()
        )
    parts.append(
        f'--{boundary}\r\nContent-Disposition: form-data; name="formData"; '
        'filename="team28_taxi_dashboard.zip"\r\n'
        "Content-Type: application/zip\r\n\r\n".encode()
        + content
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["verify", "export", "restore"])
    parser.add_argument("--url", help="Адрес Superset")
    parser.add_argument("--username", default="student")
    parser.add_argument("--id", type=int, default=2, help="ID дашборда")
    parser.add_argument("--archive", type=Path, default=Path(NAME + ".zip"))
    parser.add_argument("--database-file", help="Путь databases/...yaml внутри ZIP")
    args = parser.parse_args()
    if args.mode == "restore" and (
        not args.url or args.url.rstrip("/") == SOURCE
    ):
        parser.error("Для restore укажите адрес отдельного экземпляра Superset.")
    try:
        api = Superset(args.url or SOURCE, args.username)
        if args.mode == "verify":
            api.verify(args.id)
        elif args.mode == "export":
            api.export(args.id, args.archive)
        else:
            api.restore(args.archive, args.database_file)
    except urllib.error.HTTPError as error:
        print(f"API вернул HTTP {error.code} ({error.reason}).", file=sys.stderr)
        if error.code == 403:
            print("У пользователя нет требуемого права API.", file=sys.stderr)
        return 1
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile, yaml.YAMLError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
