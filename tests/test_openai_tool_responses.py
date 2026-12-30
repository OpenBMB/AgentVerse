import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import requests

# AgentVerse initializes the default client and probes local models on import.
with patch.dict(os.environ, {"OPENAI_API_KEY": "test", "VLLM_BASE_URL": ""}), patch(
    "requests.get", side_effect=requests.ConnectionError
):
    from agentverse.llms import OpenAIChat


class ToolResponseTest(unittest.IsolatedAsyncioTestCase):
    functions = [{"name": "submit_task"}]

    def completion(self, content, function_call=None):
        message = SimpleNamespace(content=content, function_call=function_call)
        return SimpleNamespace(
            choices=[SimpleNamespace(message=message)],
            usage=SimpleNamespace(prompt_tokens=5, completion_tokens=3, total_tokens=8),
        )

    @patch("agentverse.llms.openai.AsyncOpenAI")
    async def test_function_call_with_or_without_text(self, client):
        call = SimpleNamespace(name="submit_task", arguments='{"status": "finished"}')
        for content in ("Done", None):
            with self.subTest(content=content):
                client.return_value.chat.completions.create = AsyncMock(
                    return_value=self.completion(content, call)
                )
                result = await OpenAIChat().agenerate_response(functions=self.functions)
                self.assertEqual(result.function_name, "submit_task")
                self.assertEqual(result.function_arguments, {"status": "finished"})

    @patch("agentverse.llms.openai.AsyncOpenAI")
    async def test_async_text_with_functions_available(self, client):
        client.return_value.chat.completions.create = AsyncMock(
            return_value=self.completion("Done")
        )
        result = await OpenAIChat().agenerate_response(functions=self.functions)
        self.assertEqual(result.content, "Done")

    @patch("agentverse.llms.openai.OpenAI")
    def test_text_with_functions_available(self, client):
        client.return_value.chat.completions.create.return_value = self.completion("Done")
        result = OpenAIChat().generate_response(functions=self.functions)
        self.assertEqual(result.content, "Done")
