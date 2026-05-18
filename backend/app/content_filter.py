"""敏感词过滤"""

from app.schemas import ChatCompletionRequest, CompletionRequest, EmbeddingRequest, ImageGenerationRequest
from app.utils import find_sensitive_word


# // AIGC START
def _normalize_text(value) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        result: list[str] = []
        for item in value:
            if isinstance(item, str):
                result.append(item)
            elif isinstance(item, dict):
                result.append(str(item))
            else:
                result.append(str(item))
        return result
    return [str(value)]


def check_chat_request(request: ChatCompletionRequest) -> str | None:
    return find_sensitive_word([text for message in request.messages for text in _normalize_text(message.content)])


def check_completion_request(request: CompletionRequest) -> str | None:
    return find_sensitive_word(_normalize_text(request.prompt))


def check_embedding_request(request: EmbeddingRequest) -> str | None:
    return find_sensitive_word(_normalize_text(request.input))


def check_image_request(request: ImageGenerationRequest) -> str | None:
    return find_sensitive_word([request.prompt])
# // AIGC END
