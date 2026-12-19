import sys
from argparse import ArgumentParser
from urllib.parse import urlsplit

from play_through.arcade_browser import ArcadeBrowser
from play_through.play_through import PlayThrough
from play_through.step_failed import StepFailed


def main() -> int:
    parser = ArgumentParser(
        prog="python -m play_through",
        description="Plays through the arcade's API the way a browser would.",
    )
    parser.add_argument("url", help="where the API is, such as http://127.0.0.1:8080")
    parser.add_argument("--origin", help="the arcade's origin, if it isn't the url")
    parser.add_argument(
        "--host", help="the host name to ask for, if it isn't the url's"
    )
    arguments = parser.parse_args()
    address = urlsplit(arguments.url)
    browser = ArcadeBrowser(
        arguments.url,
        origin=arguments.origin or f"{address.scheme}://{address.netloc}",
        host=arguments.host or address.netloc,
    )
    try:
        PlayThrough(browser).run()
    except StepFailed as failure:
        print(f"FAIL  {failure}")
        return 1
    print("\nPlayed through everything the API does so far")
    return 0


if __name__ == "__main__":
    sys.exit(main())
