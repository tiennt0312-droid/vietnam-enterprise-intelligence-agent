from src.schemas import ChatRequest


def test_chat_request_defaults_thread():
    request = ChatRequest(message="Analyze this company")
    assert request.thread_id == "default"

