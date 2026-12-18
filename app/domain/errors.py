class DomainError(Exception):
    pass


class CaseNotFoundError(DomainError):
    pass


class DuplicateCaseError(DomainError):
    pass


class InvalidStateTransitionError(DomainError):
    pass


class AuditVerificationError(DomainError):
    pass


class RuntimeNotImplementedError(DomainError):
    pass


class ToolNotAllowedError(DomainError):
    pass


class PolicyRetrievalError(DomainError):
    pass


class InvestigationFailedError(DomainError):
    pass
