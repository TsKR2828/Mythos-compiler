"""Domain errors with stable, user-facing meanings."""


class MythosError(Exception):
    """Base class for expected Mythos failures."""


class SchemaValidationError(MythosError):
    """A JSON value violates a frozen schema."""


class DatabaseVersionError(MythosError):
    """The database is absent or has an incompatible schema version."""


class LicenseRejectedError(MythosError):
    """A document has an unknown license and cannot be ingested."""


class MotifChecksumError(MythosError):
    """The Motif-Index file does not match the registered checksum."""


class SourceFormatError(MythosError):
    """A source file cannot be parsed without inventing information."""


class MorphologyError(MythosError):
    """An L2 annotation or classifier request is invalid."""


class GoldenChecksumError(MorphologyError):
    """The AFT golden source does not match the registered checksum."""


class SeedBuildError(MythosError):
    """The registered R3 seed package cannot be built without alteration."""


class QuerySyntaxError(MythosError):
    """An L4 query violates the deliberately small v1.4 grammar."""


class SiteExportError(MythosError):
    """The R5 static site cannot be exported safely or completely."""


class SiteLicenseError(SiteExportError):
    """A generated site artifact violates the golden-corpus isolation gate."""
