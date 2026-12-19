"""TShop crawler errors."""


class TShopCrawlerError(Exception):
    """Base TShop crawler error."""


class TShopAccessError(TShopCrawlerError):
    """The public TShop page could not be accessed."""


class TShopParseError(TShopCrawlerError):
    """The TShop response did not contain a supported product structure."""


class TShopRobotsDeniedError(TShopCrawlerError):
    """The TShop robots policy denied the requested URL."""

