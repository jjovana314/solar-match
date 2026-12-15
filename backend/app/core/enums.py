from enum import StrEnum


class UserRole(StrEnum):
    HOMEOWNER = "homeowner"
    INSTALLER = "installer"


class RoofType(StrEnum):
    ASPHALT_SHINGLE = "asphalt_shingle"
    METAL = "metal"
    TILE = "tile"
    FLAT = "flat"


class ProjectStatus(StrEnum):
    OPEN = "open"  # accepting quotes
    CLOSED = "closed"  # homeowner accepted a quote


class QuoteStatus(StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    DECLINED = "declined"  # another quote on the project was accepted
    WITHDRAWN = "withdrawn"  # installer pulled it
