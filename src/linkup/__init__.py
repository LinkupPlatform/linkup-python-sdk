from ._client import LinkupClient
from ._errors import (
    LinkupAuthenticationError,
    LinkupBudgetLimitExceededError,
    LinkupError,
    LinkupFailedFetchError,
    LinkupFetchResponseTooLargeError,
    LinkupFetchTargetNotFoundError,
    LinkupFetchTargetUnreachableError,
    LinkupFetchUnsupportedContentTypeError,
    LinkupFetchUrlIsFileError,
    LinkupInsufficientCreditError,
    LinkupInvalidRequestError,
    LinkupIpNotWhitelistedError,
    LinkupNoResultError,
    LinkupPaymentRequiredError,
    LinkupRequestDeadlineExceededError,
    LinkupTaskNotFoundError,
    LinkupTasksQueueLimitExceededError,
    LinkupTimeoutError,
    LinkupTooManyRequestsError,
    LinkupUnknownError,
    LinkupUnsupportedTaskTypeError,
)
from ._types import (
    JSONObject,
    LinkupFetchImageExtraction,
    LinkupFetchResponse,
    LinkupFetchTask,
    LinkupFetchTaskInput,
    LinkupRawResponse,
    LinkupResearchTask,
    LinkupResearchTaskInput,
    LinkupResearchTasksPage,
    LinkupSearchImageResult,
    LinkupSearchResults,
    LinkupSearchStructuredResponse,
    LinkupSearchTask,
    LinkupSearchTaskInput,
    LinkupSearchTextResult,
    LinkupSource,
    LinkupSourcedAnswer,
    LinkupTask,
    LinkupTaskInput,
    LinkupTaskMetadata,
    LinkupTaskQuota,
    LinkupTasksPage,
)
from ._version import __version__

# Aliases to allow usage like `import linkup` and `client = linkup.Client(...)`
AuthenticationError = LinkupAuthenticationError
BudgetLimitExceededError = LinkupBudgetLimitExceededError
Client = LinkupClient
Error = LinkupError
FailedFetchError = LinkupFailedFetchError
FetchImageExtraction = LinkupFetchImageExtraction
FetchResponse = LinkupFetchResponse
FetchResponseTooLargeError = LinkupFetchResponseTooLargeError
FetchTargetNotFoundError = LinkupFetchTargetNotFoundError
FetchTargetUnreachableError = LinkupFetchTargetUnreachableError
FetchUnsupportedContentTypeError = LinkupFetchUnsupportedContentTypeError
FetchTask = LinkupFetchTask
FetchTaskInput = LinkupFetchTaskInput
FetchUrlIsFileError = LinkupFetchUrlIsFileError
InsufficientCreditError = LinkupInsufficientCreditError
InvalidRequestError = LinkupInvalidRequestError
IpNotWhitelistedError = LinkupIpNotWhitelistedError
NoResultError = LinkupNoResultError
PaymentRequiredError = LinkupPaymentRequiredError
RawResponse = LinkupRawResponse
RequestDeadlineExceededError = LinkupRequestDeadlineExceededError
ResearchTask = LinkupResearchTask
ResearchTaskInput = LinkupResearchTaskInput
ResearchTasksPage = LinkupResearchTasksPage
SearchImageResult = LinkupSearchImageResult
SearchResults = LinkupSearchResults
SearchStructuredResponse = LinkupSearchStructuredResponse
SearchTask = LinkupSearchTask
SearchTaskInput = LinkupSearchTaskInput
SearchTextResult = LinkupSearchTextResult
Source = LinkupSource
SourcedAnswer = LinkupSourcedAnswer
Task = LinkupTask
TaskNotFoundError = LinkupTaskNotFoundError
TaskInput = LinkupTaskInput
TaskMetadata = LinkupTaskMetadata
TaskQuota = LinkupTaskQuota
TasksPage = LinkupTasksPage
TasksQueueLimitExceededError = LinkupTasksQueueLimitExceededError
TimeoutError = LinkupTimeoutError  # noqa: A001
TooManyRequestsError = LinkupTooManyRequestsError
UnknownError = LinkupUnknownError
UnsupportedTaskTypeError = LinkupUnsupportedTaskTypeError

__all__ = [
    "AuthenticationError",
    "BudgetLimitExceededError",
    "Client",
    "Error",
    "FailedFetchError",
    "FetchImageExtraction",
    "FetchResponse",
    "FetchResponseTooLargeError",
    "FetchTargetNotFoundError",
    "FetchTargetUnreachableError",
    "FetchTask",
    "FetchTaskInput",
    "FetchUnsupportedContentTypeError",
    "FetchUrlIsFileError",
    "InsufficientCreditError",
    "InvalidRequestError",
    "IpNotWhitelistedError",
    "JSONObject",
    "LinkupAuthenticationError",
    "LinkupBudgetLimitExceededError",
    "LinkupClient",
    "LinkupError",
    "LinkupFailedFetchError",
    "LinkupFetchImageExtraction",
    "LinkupFetchResponse",
    "LinkupFetchResponseTooLargeError",
    "LinkupFetchTargetNotFoundError",
    "LinkupFetchTargetUnreachableError",
    "LinkupFetchTask",
    "LinkupFetchTaskInput",
    "LinkupFetchUnsupportedContentTypeError",
    "LinkupFetchUrlIsFileError",
    "LinkupInsufficientCreditError",
    "LinkupInvalidRequestError",
    "LinkupIpNotWhitelistedError",
    "LinkupNoResultError",
    "LinkupPaymentRequiredError",
    "LinkupRawResponse",
    "LinkupRequestDeadlineExceededError",
    "LinkupResearchTask",
    "LinkupResearchTaskInput",
    "LinkupResearchTasksPage",
    "LinkupSearchImageResult",
    "LinkupSearchResults",
    "LinkupSearchStructuredResponse",
    "LinkupSearchTask",
    "LinkupSearchTaskInput",
    "LinkupSearchTextResult",
    "LinkupSource",
    "LinkupSourcedAnswer",
    "LinkupTask",
    "LinkupTaskInput",
    "LinkupTaskMetadata",
    "LinkupTaskNotFoundError",
    "LinkupTaskQuota",
    "LinkupTasksPage",
    "LinkupTasksQueueLimitExceededError",
    "LinkupTimeoutError",
    "LinkupTooManyRequestsError",
    "LinkupUnknownError",
    "LinkupUnsupportedTaskTypeError",
    "NoResultError",
    "PaymentRequiredError",
    "RawResponse",
    "RequestDeadlineExceededError",
    "ResearchTask",
    "ResearchTaskInput",
    "ResearchTasksPage",
    "SearchImageResult",
    "SearchResults",
    "SearchStructuredResponse",
    "SearchTask",
    "SearchTaskInput",
    "SearchTextResult",
    "Source",
    "SourcedAnswer",
    "Task",
    "TaskInput",
    "TaskMetadata",
    "TaskNotFoundError",
    "TaskQuota",
    "TasksPage",
    "TasksQueueLimitExceededError",
    "TimeoutError",
    "TooManyRequestsError",
    "UnknownError",
    "UnsupportedTaskTypeError",
    "__version__",
]
