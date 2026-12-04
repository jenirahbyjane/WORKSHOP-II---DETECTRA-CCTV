"""Check or run the dashboard behind Cloudflare Tunnel on this computer."""

import argparse
import logging
import os


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("hostname", help="Public hostname, for example security.example.com")
    parser.add_argument("--check", action="store_true", help="Check settings and the database without starting Waitress")
    args = parser.parse_args()

    os.environ["SMART_SECURITY_PUBLIC_HOST"] = args.hostname
    os.environ["DJANGO_SETTINGS_MODULE"] = "config.internet_settings"

    import django
    from django.conf import settings
    from django.core.management import call_command
    from django.core.wsgi import get_wsgi_application
    from waitress import serve

    try:
        hostname = settings.ALLOWED_HOSTS[0]
    except ValueError as exc:
        parser.error(str(exc))

    if not (settings.STATIC_ROOT / "app.css").is_file():
        parser.error("Run manage.py collectstatic --noinput first to collect app.css.")

    if args.check:
        django.setup()
        call_command("check", deploy=True)
        call_command("check_database")
        print(f"Internet settings and database checked for https://{hostname}/", flush=True)
        return

    logging.basicConfig(level=logging.INFO)
    serve(
        get_wsgi_application(),
        listen="127.0.0.1:8001",
        trusted_proxy="127.0.0.1",
        trusted_proxy_count=1,
        trusted_proxy_headers={"x-forwarded-proto"},
        clear_untrusted_proxy_headers=True,
    )


if __name__ == "__main__":
    main()
