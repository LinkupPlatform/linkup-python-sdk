"""Input and output types for Linkup functions."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING, Any, Generic, Literal, TypeAlias, TypeVar

import pydantic

if TYPE_CHECKING:
    import httpx

T = TypeVar("T")


@dataclass(frozen=True)
class LinkupRawResponse(Generic[T]):
    """Raw HTTP response wrapper including parsed data and response headers.

    Attributes:
        data: The parsed response payload.
        headers: Case-insensitive HTTP response headers preserving repeated values.
        status_code: The HTTP status code returned by the API.
    """

    data: T
    headers: httpx.Headers
    status_code: int


class _LinkupBaseModel(pydantic.BaseModel):
    model_config = pydantic.ConfigDict(populate_by_name=True)


JSONObject: TypeAlias = dict[str, Any]


class LinkupSearchTextResult(_LinkupBaseModel):
    """A text result from a Linkup search.

    Attributes:
        type: The type of the search result, in this case "text".
        name: The name of the search result.
        url: The URL of the search result.
        content: The text of the search result.
        favicon: The favicon URL of the search result, if available.
        published_at: The publication date of the search result, if available.
    """

    type: Literal["text"]
    name: str
    url: str
    content: str
    favicon: str
    published_at: date | None = pydantic.Field(default=None, validation_alias="publishedAt")


class LinkupSearchImageResult(_LinkupBaseModel):
    """An image result from a Linkup search.

    Attributes:
        type: The type of the search result, in this case "image".
        name: The name of the image result.
        url: The URL of the image result.
    """

    type: Literal["image"]
    name: str
    url: str


class LinkupSearchResults(_LinkupBaseModel):
    """The results of the Linkup search.

    Attributes:
        results: The results of the Linkup search.
    """

    results: list[LinkupSearchTextResult | LinkupSearchImageResult]


class LinkupSource(_LinkupBaseModel):
    """A source supporting a Linkup answer.

    Attributes:
        name: The name of the source.
        url: The URL of the source.
        snippet: The text excerpt supporting the Linkup answer.
        favicon: The favicon URL of the source, if available.
        published_at: The publication date of the source, if available.
    """

    name: str
    url: str
    snippet: str
    favicon: str
    published_at: date | None = pydantic.Field(default=None, validation_alias="publishedAt")


class LinkupSourcedAnswer(_LinkupBaseModel):
    """A Linkup answer, with the sources supporting it.

    Attributes:
        answer: The answer text.
        sources: The sources supporting the answer.
    """

    answer: str
    sources: list[LinkupSource]


class LinkupSearchStructuredResponse(_LinkupBaseModel):
    """A Linkup /search structured response, with the sources supporting it.

    Attributes:
        data: The raw structured output dictionary.
        sources: The sources supporting the answer.
    """

    data: JSONObject
    sources: list[LinkupSearchTextResult | LinkupSearchImageResult]


class LinkupFetchImageExtraction(_LinkupBaseModel):
    """An image extraction from a Linkup web page fetch.

    Attributes:
        alt: The alt text of the image.
        url: The URL of the image.
    """

    alt: str
    url: str


class LinkupFetchResponse(_LinkupBaseModel):
    """The response from a Linkup web page fetch.

    Attributes:
        markdown: The cleaned up markdown content.
        favicon: The URL of the website favicon.
        raw_content: The optional raw page content.
        content_type: The type of the raw page content, if returned.
        raw_html: The optional raw HTML content. Deprecated; use raw_content instead.
        images: The optional list of extracted images.
        data: Structured data extracted from the webpage, if a schema was provided.
    """

    markdown: str
    favicon: str
    raw_content: str | None = pydantic.Field(default=None, validation_alias="rawContent")
    content_type: str | None = pydantic.Field(default=None, validation_alias="contentType")
    raw_html: str | None = pydantic.Field(default=None, validation_alias="rawHtml")
    images: list[LinkupFetchImageExtraction] | None = pydantic.Field(default=None)
    data: JSONObject | None = None


class LinkupSearchTaskInput(_LinkupBaseModel):
    """Input for creating or retrieving a search task.

    Attributes:
        query: The search query.
        depth: The search depth.
        output_type: The expected search output type.
        include_images: Whether image results should be included.
        from_date: The start date used to filter search sources, if any.
        to_date: The end date used to filter search sources, if any.
        exclude_domains: Domains to exclude from the search, if any.
        include_domains: Domains to restrict the search to, if any.
        max_results: The maximum number of search results requested, if any.
        max_tokens_per_snippet: The approximate maximum number of tokens per snippet, if any.
        include_inline_citations: Whether inline citations should be included.
        include_sources: Whether sources should be included for structured output.
        structured_output_schema: The structured output schema, if any.
    """

    query: str = pydantic.Field(validation_alias="q")
    depth: Literal["flash", "fast", "standard", "deep"]
    output_type: Literal["searchResults", "sourcedAnswer", "structured"] = pydantic.Field(
        validation_alias="outputType"
    )
    include_images: bool | None = pydantic.Field(default=None, validation_alias="includeImages")
    from_date: date | str | None = pydantic.Field(default=None, validation_alias="fromDate")
    to_date: date | str | None = pydantic.Field(default=None, validation_alias="toDate")
    exclude_domains: list[str] | None = pydantic.Field(
        default=None, validation_alias="excludeDomains"
    )
    include_domains: list[str] | None = pydantic.Field(
        default=None, validation_alias="includeDomains"
    )
    max_results: int | None = pydantic.Field(default=None, validation_alias="maxResults")
    max_tokens_per_snippet: int | None = pydantic.Field(
        default=None, validation_alias="maxTokensPerSnippet"
    )
    include_inline_citations: bool | None = pydantic.Field(
        default=None, validation_alias="includeInlineCitations"
    )
    include_sources: bool | None = pydantic.Field(default=None, validation_alias="includeSources")
    structured_output_schema: type[pydantic.BaseModel] | str | dict[str, Any] | None = (
        pydantic.Field(default=None, validation_alias="structuredOutputSchema")
    )


class LinkupResearchTaskInput(_LinkupBaseModel):
    """Input for creating or retrieving a research task.

    Attributes:
        query: The research query.
        output_type: The expected research output type.
        mode: The research mode to use, if provided.
        reasoning_depth: The reasoning depth to use, if provided.
        from_date: The start date used to filter research sources, if any.
        to_date: The end date used to filter research sources, if any.
        exclude_domains: Domains to exclude from the research sources, if any.
        include_domains: Domains to restrict the research sources to, if any.
        structured_output_schema: The structured output schema, if any.
    """

    query: str = pydantic.Field(validation_alias="q")
    output_type: Literal["sourcedAnswer", "structured"] = pydantic.Field(
        validation_alias="outputType"
    )
    mode: Literal["answer", "auto", "investigate", "research"] | None = None
    reasoning_depth: Literal["S", "M", "L", "XL"] | None = pydantic.Field(
        default=None, validation_alias="reasoningDepth"
    )
    from_date: date | str | None = pydantic.Field(default=None, validation_alias="fromDate")
    to_date: date | str | None = pydantic.Field(default=None, validation_alias="toDate")
    exclude_domains: list[str] | None = pydantic.Field(
        default=None, validation_alias="excludeDomains"
    )
    include_domains: list[str] | None = pydantic.Field(
        default=None, validation_alias="includeDomains"
    )
    structured_output_schema: type[pydantic.BaseModel] | str | dict[str, Any] | None = (
        pydantic.Field(default=None, validation_alias="structuredOutputSchema")
    )


class LinkupFetchTaskInput(_LinkupBaseModel):
    """Input for creating or retrieving a fetch task.

    Attributes:
        url: The URL requested for fetching.
        include_raw_content: Whether raw page content should be included in the fetch response.
        include_raw_html: Whether raw HTML should be included in the fetch response. Deprecated;
            use include_raw_content instead.
        render_js: Whether JavaScript rendering should be enabled.
        extract_images: Whether image extraction should be enabled.
        mode: The fetch strategy to use.
        schema_: The object JSON schema describing the data to extract, if any.
        instructions: Instructions guiding structured data extraction, if any.
    """

    url: str
    include_raw_content: bool | None = pydantic.Field(
        default=None, validation_alias="includeRawContent"
    )
    include_raw_html: bool | None = pydantic.Field(default=None, validation_alias="includeRawHtml")
    render_js: bool | None = pydantic.Field(default=None, validation_alias="renderJs")
    extract_images: bool | None = pydantic.Field(default=None, validation_alias="extractImages")
    mode: Literal["standard", "pro"] | None = None
    schema_: type[pydantic.BaseModel] | str | dict[str, Any] | None = pydantic.Field(
        default=None, validation_alias="schema"
    )
    instructions: str | None = None


LinkupTaskInput = LinkupSearchTaskInput | LinkupFetchTaskInput | LinkupResearchTaskInput


class LinkupTaskMetadata(_LinkupBaseModel):
    """Pagination metadata returned by list endpoints.

    Attributes:
        page: The current page number.
        page_size: The number of tasks per page.
        total: The total number of tasks matching the request.
        total_pages: The total number of available pages.
    """

    page: int
    page_size: int = pydantic.Field(validation_alias="pageSize")
    total: int
    total_pages: int = pydantic.Field(validation_alias="totalPages")


class LinkupTaskQuota(_LinkupBaseModel):
    """Task quota information returned by list_tasks.

    Attributes:
        in_flight: The number of tasks currently in flight.
        limit: The maximum number of in-flight tasks allowed.
    """

    in_flight: int = pydantic.Field(validation_alias="inFlight")
    limit: int


class LinkupSearchTask(_LinkupBaseModel):
    """A search task returned by the Linkup API.

    Attributes:
        created_at: The task creation timestamp.
        error: The task error message, if the task failed.
        id: The task identifier.
        input: The normalized search input for this task.
        output: The parsed search results, sourced answer, sourced structured response, or raw
            structured output dictionary, if available.
        status: The current task status.
        type: The task type, in this case "search".
        updated_at: The last task update timestamp.
    """

    created_at: str = pydantic.Field(validation_alias="createdAt")
    error: str | None = None
    id: str
    input: LinkupSearchTaskInput
    output: (
        LinkupSearchResults
        | LinkupSourcedAnswer
        | LinkupSearchStructuredResponse
        | JSONObject
        | None
    ) = None
    status: Literal["pending", "processing", "completed", "failed"]
    type: Literal["search"]
    updated_at: str = pydantic.Field(validation_alias="updatedAt")


class LinkupFetchTask(_LinkupBaseModel):
    """A fetch task returned by the Linkup API.

    Attributes:
        created_at: The task creation timestamp.
        error: The task error message, if the task failed.
        id: The task identifier.
        input: The normalized fetch input for this task.
        output: The parsed fetch output, if available.
        status: The current task status.
        type: The task type, in this case "fetch".
        updated_at: The last task update timestamp.
    """

    created_at: str = pydantic.Field(validation_alias="createdAt")
    error: str | None = None
    id: str
    input: LinkupFetchTaskInput
    output: LinkupFetchResponse | None = None
    status: Literal["pending", "processing", "completed", "failed"]
    type: Literal["fetch"]
    updated_at: str = pydantic.Field(validation_alias="updatedAt")


class LinkupResearchTask(_LinkupBaseModel):
    """A research task returned by the Linkup API.

    Attributes:
        created_at: The task creation timestamp.
        error: The task error message, if the task failed.
        id: The task identifier.
        input: The normalized research input for this task.
        output: The parsed sourced answer, or raw structured output dictionary, if available.
        status: The current task status.
        type: The task type, in this case "research".
        updated_at: The last task update timestamp.
    """

    created_at: str = pydantic.Field(validation_alias="createdAt")
    error: str | None = None
    id: str
    input: LinkupResearchTaskInput
    output: LinkupSourcedAnswer | JSONObject | None = None
    status: Literal["pending", "processing", "completed", "failed"]
    type: Literal["research"]
    updated_at: str = pydantic.Field(validation_alias="updatedAt")


LinkupTask = LinkupSearchTask | LinkupFetchTask | LinkupResearchTask


class LinkupResearchTasksPage(_LinkupBaseModel):
    """Paginated research task list.

    Attributes:
        data: The research tasks in the current page.
        metadata: Pagination metadata for the result page.
    """

    data: list[LinkupResearchTask]
    metadata: LinkupTaskMetadata


class LinkupTasksPage(_LinkupBaseModel):
    """Paginated task list.

    Attributes:
        data: The tasks in the current page.
        metadata: Pagination metadata for the result page.
        quota: Task quota information for the authenticated organization.
    """

    data: list[LinkupTask]
    metadata: LinkupTaskMetadata
    quota: LinkupTaskQuota
