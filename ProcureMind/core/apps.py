"""
Core application configuration.

This file includes a custom startup hook that patches Django's internal
`createsuperuser` behavior. The purpose of this customization is to ensure that
when running `python manage.py createsuperuser`, the default username suggested
by Django will always be **'sthem'** instead of relying on the system username.

This improves workflow consistency and prevents accidental exposure of host
system usernames when creating admin accounts.
"""

from django.apps import AppConfig
import getpass


class CoreConfig(AppConfig):
    """
    Core application configuration class.

    Django automatically loads this config when the project starts.
    The `ready()` method below is executed once on application startup, making it
    the ideal place to patch internal Django behavior safely.
    """

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core'

    def ready(self):
        """
        Override Django's default `createsuperuser` username behavior.

        Key actions performed:
        ---------------------------------------------------------------
        1. Monkey-patch `getpass.getuser()` to always return **'sthem'**.
           - Django uses this function internally when suggesting the default
             username during superuser creation.

        2. Patch Django's internal `get_default_username()` used by the
           `createsuperuser` management command.
           - Ensures the username 'sthem' is validated and only suggested if it
             does not already exist in the database.

        This patch is safe, contained, and runs only on startup.
        """

        # --- Patch 1: Override system username detection ---
        # Django normally uses getpass.getuser() to suggest the superuser username.
        # We override it to always return 'sthem'.
        getpass.getuser = lambda: 'sthem'

        # --- Patch 2: Override Django's default username suggestion logic ---
        try:
            # Import the module responsible for superuser creation
            import django.contrib.auth.management.commands.createsuperuser as createsuperuser_module
            from django.contrib.auth import models as auth_app
            from django.core import exceptions

            def patched_get_default_username(check_db=True, database='default'):
                """
                Custom version of Django's username suggestion logic.

                Returns:
                    str: 'sthem' if valid, available, and database-safe.
                """

                # If the User model is swapped, return empty to avoid conflicts
                if auth_app.User._meta.swapped:
                    return ""

                default_username = 'sthem'  # <-- Your forced default username

                # --- Validate username against Django's validators ---
                try:
                    auth_app.User._meta.get_field("username").run_validators(default_username)
                except exceptions.ValidationError:
                    # If validation fails, return empty and allow normal behavior
                    return ""

                # --- Ensure the username 'sthem' is not already taken ---
                if check_db and default_username:
                    try:
                        auth_app.User._default_manager.db_manager(database).get(
                            username=default_username,
                        )
                    except auth_app.User.DoesNotExist:
                        pass  # Username is available → safe to use
                    else:
                        return ""  # Username already exists → do not suggest

                return default_username

            # Apply the monkey patch to Django’s internal function
            createsuperuser_module.get_default_username = patched_get_default_username

        except Exception:
            # Fails silently — this ensures your project still runs normally even
            # if Django internals change or the patch fails.
            pass
