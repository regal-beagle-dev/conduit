from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.db import IntegrityError, transaction

from conduit.users.models import User


class FirstAdmin:
    ALREADY_THERE = "The arcade already has an admin, so none was made"
    NOT_ASKED_FOR = (
        "The arcade has no admin yet. Set FIRST_ADMIN_USERNAME and "
        "FIRST_ADMIN_PASSWORD to make one"
    )
    MADE = "Made {username} the arcade's first admin"
    HALF_SET = "FIRST_ADMIN_USERNAME and FIRST_ADMIN_PASSWORD have to be set together"
    TOO_WEAK = "FIRST_ADMIN_PASSWORD can't be used: {reasons}"
    NAME_TAKEN = (
        "FIRST_ADMIN_USERNAME is the name of a user who isn't an admin. Choose "
        "another name"
    )

    def __init__(self, username: str, password: str) -> None:
        self.username = username
        self.password = password

    def ensure(self) -> str:
        if self._there_is_an_admin():
            return self.ALREADY_THERE
        if not self.username and not self.password:
            return self.NOT_ASKED_FOR
        if not self.username or not self.password:
            raise ImproperlyConfigured(self.HALF_SET)
        self._refuse_a_weak_password()
        try:
            with transaction.atomic():
                User.objects.create_superuser(self.username, password=self.password)
        except IntegrityError as refusal:
            if self._there_is_an_admin():
                return self.ALREADY_THERE
            raise ImproperlyConfigured(self.NAME_TAKEN) from refusal
        return self.MADE.format(username=self.username)

    @staticmethod
    def _there_is_an_admin() -> bool:
        return User.objects.filter(**User.ADMIN).exists()

    def _refuse_a_weak_password(self) -> None:
        try:
            validate_password(self.password, User(username=self.username))
        except ValidationError as refusal:
            reasons = " ".join(refusal.messages)
            raise ImproperlyConfigured(
                self.TOO_WEAK.format(reasons=reasons)
            ) from refusal
