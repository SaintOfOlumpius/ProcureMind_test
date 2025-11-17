"""
Custom createsuperuser command with default username 'sthem'.

This command overrides Django's built-in createsuperuser to use 'sthem' as the default username.
"""
import getpass
import os
import re

# CRITICAL: Patch getpass.getuser and get_default_username at module import time
# This must happen BEFORE Django's command is imported
_original_getuser = getpass.getuser
getpass.getuser = lambda: 'sthem'

# Import Django's createsuperuser module to patch it
import django.contrib.auth.management.commands.createsuperuser as django_createsuperuser_module

# Patch get_default_username in Django's module BEFORE importing Command
def patched_get_default_username(check_db=True, database='default'):
    """Return 'sthem' as default username instead of system username."""
    from django.contrib.auth import models as auth_app
    from django.core import exceptions
    
    if auth_app.User._meta.swapped:
        return ""
    
    default_username = 'sthem'
    
    # Run the username validator
    try:
        auth_app.User._meta.get_field("username").run_validators(default_username)
    except exceptions.ValidationError:
        return ""
    
    # Don't return the default username if it is already taken.
    if check_db and default_username:
        try:
            auth_app.User._default_manager.db_manager(database).get(
                username=default_username,
            )
        except auth_app.User.DoesNotExist:
            pass
        else:
            return ""
    return default_username

# Patch Django's module BEFORE importing Command class
django_createsuperuser_module.get_default_username = patched_get_default_username

# Now import Django's Command class (it will use our patched functions)
from django.contrib.auth.management.commands.createsuperuser import Command as BaseCommand


class Command(BaseCommand):
    help = 'Create a superuser account with default username suggestion "sthem"'

    def _get_input_message(self, field, default=None):
        """
        Override to replace default username with 'sthem' for username field.
        This is where Django constructs the prompt message.
        """
        # If this is the username field, always use 'sthem' as default
        if field.name == 'username':
            default = 'sthem'
        # Call parent to build the message
        return super()._get_input_message(field, default)

    def get_input_data(self, field, message, default=None):
        """
        Override to ensure username field uses 'sthem' as default.
        """
        # If this is the username field, ensure default is 'sthem'
        if field.name == 'username':
            default = 'sthem'
            # Also fix the message in case it wasn't caught by _get_input_message
            message = re.sub(
                r"\(leave blank to use '[^']+'\)",
                "(leave blank to use 'sthem')",
                message
            )
        
        # Call parent method
        return super().get_input_data(field, message, default)

    def handle(self, *args, **options):
        """
        Override handle to intercept get_default_username call and replace with 'sthem'.
        """
        # Ensure patches are in place
        getpass.getuser = lambda: 'sthem'
        createsuperuser_module.get_default_username = patched_get_default_username
        
        # Import what we need from parent
        from django.contrib.auth.management.commands.createsuperuser import PASSWORD_FIELD
        from django.core.management import CommandError
        from django.core import exceptions
        from django.utils.text import capfirst
        from django.db import DEFAULT_DB_ALIAS
        
        # Get the User model
        User = self.UserModel
        username_field = self.username_field
        database = options.get('database', DEFAULT_DB_ALIAS)
        
        # Get username from options or prompt
        username = options.get(username_field.name)
        verbose_field_name = username_field.verbose_name
        
        # Handle password field
        user_data = {}
        try:
            User._meta.get_field(PASSWORD_FIELD)
        except exceptions.FieldDoesNotExist:
            pass
        else:
            user_data[PASSWORD_FIELD] = None
        
        # Interactive mode - prompt for username
        if options.get('interactive', True):
            if hasattr(self.stdin, "isatty") and not self.stdin.isatty():
                from django.core.management import NotRunningInTTYException
                raise NotRunningInTTYException
            
            # Use 'sthem' as default username instead of calling get_default_username
            # IMPORTANT: Hardcode 'sthem' here - don't call get_default_username at all
            default_username = 'sthem'
            
            # Debug: Print to verify we're using our command
            if options.get('verbosity', 1) >= 2:
                self.stdout.write("Using custom createsuperuser command with default 'sthem'")
            
            if username:
                error_msg = self._validate_username(username, verbose_field_name, database)
                if error_msg:
                    self.stderr.write(error_msg)
                    username = None
            elif username == "":
                raise CommandError(
                    "%s cannot be blank." % capfirst(verbose_field_name)
                )
            
            # Prompt for username with 'sthem' as default
            while username is None:
                message = self._get_input_message(username_field, default_username)
                username = self.get_input_data(username_field, message, default_username)
                if username:
                    error_msg = self._validate_username(username, verbose_field_name, database)
                    if error_msg:
                        self.stderr.write(error_msg)
                        username = None
                        continue
        
        user_data[username_field.name] = username
        
        # Get password
        password = None
        if options.get('interactive', True):
            password = options.get(PASSWORD_FIELD)
            while password is None:
                password = self._get_pass()
                password2 = self._get_pass("Password (again): ")
                if password != password2:
                    self.stderr.write("Error: Your passwords didn't match.")
                    password = None
                    continue
                if password.strip() == "":
                    self.stderr.write("Error: Blank passwords aren't allowed.")
                    password = None
                    continue
        
        if PASSWORD_FIELD in user_data:
            user_data[PASSWORD_FIELD] = password
        
        # Get email if needed
        if User.USERNAME_FIELD != 'email':
            email_field = User._meta.get_field('email')
            email = options.get('email')
            if options.get('interactive', True):
                if email:
                    error_msg = self._validate_username(email, email_field.verbose_name, database)
                    if error_msg:
                        self.stderr.write(error_msg)
                        email = None
                while email is None:
                    message = self._get_input_message(email_field)
                    email = self.get_input_data(email_field, message)
                    if email:
                        error_msg = self._validate_username(email, email_field.verbose_name, database)
                        if error_msg:
                            self.stderr.write(error_msg)
                            email = None
            user_data['email'] = email
        
        # Create the user
        try:
            User._default_manager.db_manager(database).create_superuser(**user_data)
        except Exception as e:
            raise CommandError("Error: %s" % e)
        
        if options.get('verbosity', 1) >= 1:
            self.stdout.write(
                "Superuser created successfully."
            )

