import enum


class Provider(str, enum.Enum):
    GITHUB = "github"
    BITBUCKET = "bitbucket"


class IntegrationStatus(str, enum.Enum):
    ACTIVE = "active"
    NEEDS_REAUTH = "needs_reauth"
    DISCONNECTED = "disconnected"

class PullRequestState(str, enum.Enum):
    OPEN = "open"
    MERGED = "merged"
    CLOSED = "closed"