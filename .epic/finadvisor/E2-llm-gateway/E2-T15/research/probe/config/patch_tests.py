"""Adds the E2-T15 tests to a COPY of tests/kong/test_render.py (argv[1])."""

from __future__ import annotations

import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text()


def replace(old: str, new: str) -> None:
    global text
    assert text.count(old) == 1, old
    text = text.replace(old, new)


replace(
    'RATE = "KONG_LLM_RATE_LIMIT_PER_MINUTE"\n',
    'RATE = "KONG_LLM_RATE_LIMIT_PER_MINUTE"\n'
    "# Arch 12.3, USD per 1M tokens: model, in, cached in, out. llm_ledger stays the spend truth.\n"
    "TRACED = {\n"
    '    "answer": ("gpt-6.1-terra", 1.00, 0.05, 5.00),\n'
    '    "degrade": ("gpt-6-luna", 0.10, 0.01, 0.50),\n'
    '    "aux": ("gpt-6-luna", 0.10, 0.01, 0.50),\n'
    '    "offline": ("gpt-6.2-sol", 2.00, 0.10, 10.00),\n'
    '    "embeddings": ("text-embedding-3-small", 0.02, 0.02, 0),\n'
    "}\n"
    "LANGFUSE = {\n"
    '    "LANGFUSE_HOST": "https://cloud.langfuse.com",\n'
    '    "LANGFUSE_PUBLIC_KEY": "demo-lf-public",\n'
    '    "LANGFUSE_SECRET_KEY": "demo-lf-secret",\n'
    "}\n",
)
replace(
    'want = {"key-auth", "rate-limiting", "request-transformer"}',
    'want = {"key-auth", "rate-limiting", "request-transformer", "langfuse-tracer"}',
)
replace(
    'for name, template in (("EMBED_MODEL", "{}"), ("OPENAI_UPSTREAM_URL", "http://{}")):',
    "for name, template in (\n"
    '            ("ANSWER_MODEL", "{}"),\n'
    '            ("DEGRADE_MODEL", "{}"),\n'
    '            ("AUX_MODEL", "{}"),\n'
    '            ("OFFLINE_MODEL", "{}"),\n'
    '            ("EMBED_MODEL", "{}"),\n'
    '            ("OPENAI_UPSTREAM_URL", "http://{}"),\n'
    "        ):",
)
replace(
    "    def test_rate_limit(self) -> None:\n",
    '''    def test_tracer_on_every_route(self) -> None:
        for offline in ("false", "true"):
            services = self.services(KONG_OFFLINE_ROUTE_ENABLED=offline, **LANGFUSE)
            for name, service in services.items():
                with self.subTest(route=name, offline=offline):
                    plugins = self.plugins(service)
                    self.assertEqual(len(plugins), 5 if name == "embeddings" else 4)
                    model, price_in, cached, price_out = TRACED[name]
                    self.assertEqual(
                        plugins["langfuse-tracer"],
                        {
                            "route": name,
                            "model": model,
                            "price_in": price_in,
                            "price_cached_in": cached,
                            "price_out": price_out,
                            "langfuse_host": "https://cloud.langfuse.com",
                            "public_key": "{vault://env/langfuse-public-key}",
                            "secret_key": "{vault://env/langfuse-secret-key}",
                        },
                    )
        other = self.services(ANSWER_MODEL="m-1.2", EMBED_MODEL="e-1")
        self.assertEqual(self.plugins(other["answer"])["langfuse-tracer"]["model"], "m-1.2")
        self.assertEqual(self.plugins(other["embeddings"])["langfuse-tracer"]["model"], "e-1")
        result, _ = self.render(ANSWER_MODEL='a"b')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ANSWER_MODEL", result.stderr)

    def assert_export_off(self, env: dict[str, str | None], named: str) -> None:
        result, out = self.render(**env)
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = [line for line in result.stderr.splitlines() if "Langfuse export is off" in line]
        self.assertEqual(len(lines), 1, result.stderr)
        self.assertIn(named, lines[0])
        for service in json.loads(out.read_text())["services"]:
            tracer = self.plugins(service)["langfuse-tracer"]
            self.assertFalse({"langfuse_host", "public_key", "secret_key"} & set(tracer))

    def test_bad_langfuse_host_turns_export_off(self) -> None:
        for value in (
            None,
            "",
            "  ",
            "REPLACE_ME",
            "cloud.langfuse.com",
            "https://",
            "https://u:p@host.example",
            "http://langfuse.example.com",
            "https://x.example/api",
            "https://x.example//",
            "https://x.example?a=1",
            'https://x"y',
            "https://x\\\\y",
            "https://x|y",
            "https://x&y",
            "https://x\\ny",
            "https://__KONG_LLM_API_KEY__",
            "https://h:abc",
            "https://h:",
        ):
            with self.subTest(value=value):
                env = {**LANGFUSE, "LANGFUSE_HOST": value}
                self.assert_export_off(env, "LANGFUSE_HOST")
                if value and value.strip() and value != "REPLACE_ME":
                    self.assertNotIn(value, self.render(**env)[0].stderr)

    def test_good_langfuse_host(self) -> None:
        stub = "http://openai-stub:8080"
        for value, upstream, want in (
            ("https://us.cloud.langfuse.com/", None, "https://us.cloud.langfuse.com"),
            ("https://langfuse.example:8443", None, "https://langfuse.example:8443"),
            ("http://langfuse-stub:4318", stub, "http://langfuse-stub:4318"),
        ):
            with self.subTest(value=value):
                env = {**LANGFUSE, "LANGFUSE_HOST": value, "OPENAI_UPSTREAM_URL": upstream}
                for service in self.services(**env).values():
                    self.assertEqual(self.plugins(service)["langfuse-tracer"]["langfuse_host"], want)

    def test_blank_langfuse_key_turns_export_off(self) -> None:
        for key in ("LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY"):
            for value in (None, "", "   ", "REPLACE_ME"):
                with self.subTest(key=key, value=value):
                    self.assert_export_off({**LANGFUSE, key: value}, key)

    def test_debug_log_variables_refused(self) -> None:
        # The image's own KONG_* settings must pass the check.
        self.config(**{k: v for k, v in image_env().items() if k.startswith("KONG_")})
        for name, value in (
            ("KONG_LOG_LEVEL_FILE", "/run/level"),
            ("KONG_NGINX_PROXY_ERROR_LOG", "/dev/stderr debug"),
            ("KONG_NGINX_HTTP_ERROR_LOG", "/dev/stderr debug"),
            ("KONG_NGINX_MAIN_ERROR_LOG", "/dev/stderr debug"),
            ("KONG_NGINX_LOCATION_ERROR_LOG", "/dev/stderr debug"),
            ("KONG_nginx_proxy_error_log", "/dev/stderr debug"),
            ("KONG_PROXY_ERROR_LOG", "/dev/stderr debug;#"),
            ("KONG_PROXY_ERROR_LOG_FILE", "/run/error-log"),
        ):
            with self.subTest(name=name):
                result, out = self.render(**{name: value})
                self.assertNotEqual(result.returncode, 0)
                self.assertRegex(result.stderr, rf"\\b{name}\\b")
                self.assertNotIn(OPENAI, result.stdout + result.stderr)
                self.assertFalse(out.exists())

    def test_rate_limit(self) -> None:
''',
)
replace(
    "    def test_image_settings(self) -> None:\n        found = instructions()\n",
    "    def test_compose_langfuse_env(self) -> None:\n"
    '        compose = [line.strip() for line in read("docker-compose.yml").splitlines()]\n'
    "        for name in LANGFUSE:\n"
    '            self.assertIn(f"{name}: ${{{name}:-}}", compose)\n'
    "\n"
    "    def test_image_settings(self) -> None:\n"
    "        found = instructions()\n"
    "        self.assertIn(\n"
    '            "COPY --chmod=0755 plugins/langfuse-tracer "\n'
    '            "/usr/local/share/lua/5.1/kong/plugins/langfuse-tracer",\n'
    "            found,\n"
    "        )\n",
)
replace(
    '            ("KONG_ADMIN_LISTEN", "off"),\n',
    '            ("KONG_ADMIN_LISTEN", "off"),\n'
    '            ("KONG_PLUGINS", "bundled,langfuse-tracer"),\n',
)
path.write_text(text)
