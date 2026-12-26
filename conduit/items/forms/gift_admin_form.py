from django import forms

from conduit.core.slugs import ItemSlug
from conduit.items.models import Gift
from conduit.players.models import Player


class GiftAdminForm(forms.ModelForm):
    ITEMS_LIST = "arcade-items"
    NOT_AN_ITEM = f"That isn't an item's id. One looks like {ItemSlug.EXAMPLE}"

    player = forms.ModelChoiceField(queryset=Player.objects.order_by("nickname"))
    item = forms.CharField(
        max_length=ItemSlug.MAX_LENGTH,
        widget=forms.TextInput(attrs={"list": ITEMS_LIST, "autocomplete": "off"}),
        help_text=(
            "Pick one from the arcade's list, or type its id. Free items aren't "
            "offered: everyone has those."
        ),
    )
    note = forms.CharField(
        max_length=Gift.NOTE_MAX_LENGTH,
        help_text="What it is for. The player sees this when they find it.",
    )

    class Meta:
        model = Gift
        fields = ("player", "item", "note")

    def clean_item(self) -> str:
        item = self.cleaned_data["item"].strip()
        if not ItemSlug.is_valid(item):
            raise forms.ValidationError(self.NOT_AN_ITEM)
        return item
