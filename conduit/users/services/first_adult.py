from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.db import IntegrityError, transaction

from conduit.users.models import User


class FirstAdult:
    ALREADY_THERE = "The arcade already has an adult, so none was made"
    NOT_ASKED_FOR = (
        "The arcade has no adult yet. Set FIRST_ADULT_USERNAME and "
        "FIRST_ADULT_PASSWORD to make one"
    )
    MADE = "Made {username} the arcade's first adult"
    HALF_SET = "FIRST_ADULT_USERNAME and FIRST_ADULT_PASSWORD have to be set together"
    TOO_WEAK = "FIRST_ADULT_PASSWORD can't be used: {reasons}"

    def __init__(self, username: str, password: str) -> None:
        self.username = username
        self.password = password

    def ensure(self) -> str:
        if User.objects.exists():
            return self.ALREADY_THERE
        if not self.username and not self.password:
            return self.NOT_ASKED_FOR
        if not self.username or not self.password:
            raise ImproperlyConfigured(self.HALF_SET)
        self._refuse_a_weak_password()
        try:
            with transaction.atomic():
                User.objects.create_superuser(self.username, password=self.password)
        except IntegrityError:
            return self.ALREADY_THERE
        return self.MADE.format(username=self.username)

    def _refuse_a_weak_password(self) -> None:
        try:
            validate_password(self.password, User(username=self.username))
        except ValidationError as refusal:
            reasons = " ".join(refusal.messages)
            raise ImproperlyConfigured(
                self.TOO_WEAK.format(reasons=reasons)
            ) from refusal
