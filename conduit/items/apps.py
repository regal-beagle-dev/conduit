from django.apps import AppConfig


class ItemsConfig(AppConfig):
    name = "conduit.items"
    verbose_name = "Items"

    # A player is sent back with their points, but players sits below the apps that know
    # them. So this app hands the answer down, and players never imports it.
    def ready(self) -> None:
        from conduit.core.points import PlayerPointsSource
        from conduit.items.services import PlayerPoints

        PlayerPointsSource.use(lambda player: PlayerPoints(player).left())
