from django import forms
from django.contrib.auth.forms import UserChangeForm

from conduit.users.models import User
from conduit.users.services import PinShape, UserPin


class UserAdminForm(UserChangeForm):
    NOT_A_PIN = "A PIN is 4 to 8 digits."
    TAKEN = "Someone else already has that PIN. Choose a different one."

    new_pin = forms.CharField(
        label="New PIN",
        required=False,
        # A browser would otherwise fill this in with the password it saved.
        widget=forms.PasswordInput(
            attrs={"autocomplete": "new-password", "inputmode": "numeric"}
        ),
        help_text=(
            "4 to 8 digits. It opens the settings for grown-ups inside the arcade, "
            "and nothing else. Leave this empty to keep the PIN they have."
        ),
    )

    def clean_new_pin(self) -> str:
        pin = self.cleaned_data["new_pin"]
        if not pin:
            return pin
        if not PinShape.is_valid(pin):
            raise forms.ValidationError(self.NOT_A_PIN)
        if UserPin(self.instance).is_someone_elses(pin):
            raise forms.ValidationError(self.TAKEN)
        return pin

    def save(self, commit: bool = True) -> User:
        user = super().save(commit=False)
        if self.cleaned_data["new_pin"]:
            UserPin(user).set(self.cleaned_data["new_pin"])
        if commit:
            user.save()
            self.save_m2m()
        return user
