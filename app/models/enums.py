import enum


class Provider(str, enum.Enum):
    GITHUB = "github"
    BITBUCKET = "bitbucket"


class IntegrationStatus(str, enum.Enum):
    ACTIVE = "active"
    NEEDS_REAUTH = "needs_reauth"
    DISCONNECTED = "disconnected"