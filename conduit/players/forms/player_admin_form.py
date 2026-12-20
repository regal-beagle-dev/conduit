from django import forms

from conduit.core.times import TimeZoneName
from conduit.groups.models import Group
from conduit.players.models import Player
from conduit.players.services import PlayerRoster


class PlayerAdminForm(forms.ModelForm):
    time_zone = forms.ChoiceField(
        choices=TimeZoneName.choices,
        initial=TimeZoneName.DEFAULT,
        help_text="Where the player lives. It decides when their day starts.",
    )

    class Meta:
        model = Player
        fields = ("nickname", "time_zone")

    def clean_nickname(self) -> str:
        nickname = self.cleaned_data["nickname"]
        if PlayerRoster(self._group_id()).has_another_called(nickname, self.instance):
            raise forms.ValidationError(PlayerRoster.NICKNAME_TAKEN)
        return nickname

    def save(self, commit: bool = True) -> Player:
        self.instance.group_id = self._group_id()
        return super().save(commit)

    def _group_id(self) -> str:
        return self.instance.group_id or Group.objects.home().id
