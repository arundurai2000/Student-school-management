import os
import re

import requests

COOKIE_NAMES = ("accessToken", "refreshToken", "csrfToken")


class BackendApiClient:
    def __init__(self):
        self.base_url = os.getenv("BACKEND_API_URL", "http://localhost:5007/api/v1")
        self.username = os.getenv("BACKEND_USERNAME", "admin@school-admin.com")
        self.password = os.getenv("BACKEND_PASSWORD", "3OU4zn3q6Zh9")
        self.session = requests.Session()

    def _parse_set_cookie_headers(self, response):
        cookies = {}
        set_cookie_headers = []

        try:
            set_cookie_headers = response.raw._original_response.msg.get_all("Set-Cookie") or []
        except AttributeError:
            header = response.headers.get("Set-Cookie")
            if header:
                set_cookie_headers = [header]

        for header in set_cookie_headers:
            for name in COOKIE_NAMES:
                match = re.search(rf"{re.escape(name)}=([^;]+)", header)
                if match:
                    cookies[name] = match.group(1)

        return cookies

    def _authenticate(self):
        response = self.session.post(
            f"{self.base_url}/auth/login",
            json={"username": self.username, "password": self.password},
        )
        response.raise_for_status()

        # Backend sets Secure cookies; over HTTP, requests won't store them automatically.
        cookies = self._parse_set_cookie_headers(response)
        for name, value in cookies.items():
            self.session.cookies.set(name, value, path="/")

        for cookie in response.cookies:
            self.session.cookies.set(cookie.name, cookie.value, path="/")

        csrf_token = (
            cookies.get("csrfToken")
            or self.session.cookies.get("csrfToken")
            or response.cookies.get("csrfToken")
        )
        if not csrf_token:
            raise RuntimeError("Authentication succeeded but CSRF token cookie is missing")

        return csrf_token

    def get_student(self, student_id):
        csrf_token = self._authenticate()
        response = self.session.get(
            f"{self.base_url}/students/{student_id}",
            headers={"X-CSRF-TOKEN": csrf_token},
        )
        response.raise_for_status()
        return response.json()
