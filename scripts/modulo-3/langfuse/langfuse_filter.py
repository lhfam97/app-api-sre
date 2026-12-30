"""
title: Langfuse Filter Pipeline
author: open-webui
date: 2025-06-16
version: 1.8.0
license: MIT
description: A filter pipeline that uses Langfuse.
requirements: langfuse<3.0.0
"""

from typing import List, Optional
import os
import uuid
import json

from pydantic import BaseModel
from langfuse import Langfuse
from langfuse.api.resources.commons.errors.unauthorized_error import (
    UnauthorizedError,
)


def get_last_assistant_message_obj(messages: List[dict]) -> dict:
    for message in reversed(messages):
        if message["role"] == "assistant":
            return message
    return {}


def get_last_assistant_message(messages: List[dict]) -> str:
    for message in reversed(messages):
        if message["role"] == "assistant":
            content = message.get("content", "")
            if isinstance(content, list):
                parts = []
                for part in content:
                    if isinstance(part, dict) and part.get("type") == "text":
                        parts.append(part.get("text", ""))
                    elif isinstance(part, str):
                        parts.append(part)
                return "\n".join(parts)
            return content if isinstance(content, str) else str(content)
    return ""


class Filter:
    class Valves(BaseModel):
        secret_key: str = ""
        public_key: str = ""
        host: str = "http://langfuse:3000"
        insert_tags: bool = True
        use_model_name_instead_of_id_for_generation: bool = False
        debug: bool = False

    def __init__(self):
        self.type = "filter"
        self.name = "Langfuse Filter"

        self.valves = self.Valves(
            **{
                "secret_key": os.getenv("LANGFUSE_SECRET_KEY", ""),
                "public_key": os.getenv("LANGFUSE_PUBLIC_KEY", ""),
                "host": os.getenv("LANGFUSE_HOST", "http://langfuse:3000"),
                "debug": False,
            }
        )

        self.langfuse = None
        self.chat_traces = {}
        self.model_names = {}
        self.GENERATION_TASKS = {"llm_response"}

    def log(self, message: str):
        if self.valves.debug:
            print(f"[Langfuse Filter] {message}")

    async def on_startup(self):
        self.set_langfuse()

    async def on_shutdown(self):
        if self.langfuse:
            self.langfuse.flush()

    async def on_valves_updated(self):
        self.set_langfuse()

    def set_langfuse(self):
        if not self.valves.secret_key or not self.valves.public_key:
            self.log("Missing secret_key or public_key, skipping init")
            return
        try:
            self.langfuse = Langfuse(
                secret_key=self.valves.secret_key,
                public_key=self.valves.public_key,
                host=self.valves.host,
                debug=self.valves.debug,
            )
            self.langfuse.auth_check()
            self.log("Client initialized successfully")
        except UnauthorizedError:
            self.log("Credentials incorrect — check your keys and host")
            self.langfuse = None
        except Exception as e:
            self.log(f"Init error: {e}")
            self.langfuse = None

    def _build_tags(self, task_name: str) -> list:
        tags_list = []
        if self.valves.insert_tags:
            tags_list.append("open-webui")
            if task_name not in ["user_response", "llm_response"]:
                tags_list.append(task_name)
        return tags_list

    async def inlet(self, body: dict, user: Optional[dict] = None) -> dict:
        if not self.langfuse:
            self.set_langfuse()
            if not self.langfuse:
                return body

        metadata = body.get("metadata", {})
        chat_id = metadata.get("chat_id", str(uuid.uuid4()))

        if chat_id == "local":
            session_id = metadata.get("session_id")
            chat_id = f"temporary-session-{session_id}"

        metadata["chat_id"] = chat_id
        body["metadata"] = metadata

        model_info = metadata.get("model", {})
        model_id = body.get("model")

        if chat_id not in self.model_names:
            self.model_names[chat_id] = {"id": model_id}
        else:
            self.model_names[chat_id]["id"] = model_id

        if isinstance(model_info, dict) and "name" in model_info:
            self.model_names[chat_id]["name"] = model_info["name"]

        if "model" not in body or "messages" not in body:
            return body

        user_email = user.get("email") if user else None
        task_name = metadata.get("task", "user_response")
        tags_list = self._build_tags(task_name)

        if chat_id not in self.chat_traces:
            trace_payload = {
                "name": f"chat:{chat_id}",
                "input": body,
                "user_id": user_email,
                "metadata": metadata,
                "session_id": chat_id,
            }
            if tags_list:
                trace_payload["tags"] = tags_list

            trace = self.langfuse.trace(**trace_payload)
            self.chat_traces[chat_id] = trace
            self.log(f"New trace for chat_id: {chat_id}")
        else:
            trace = self.chat_traces[chat_id]
            if tags_list:
                trace.update(tags=tags_list)
            self.log(f"Reusing trace for chat_id: {chat_id}")

        metadata["type"] = task_name
        metadata["interface"] = "open-webui"

        if task_name in self.GENERATION_TASKS:
            model_id = self.model_names.get(chat_id, {}).get("id", body["model"])
            model_name = self.model_names.get(chat_id, {}).get("name", "unknown")
            model_value = (
                model_name
                if self.valves.use_model_name_instead_of_id_for_generation
                else model_id
            )
            metadata["model_id"] = model_id
            metadata["model_name"] = model_name

            generation_payload = {
                "name": f"{task_name}:{str(uuid.uuid4())}",
                "model": model_value,
                "input": body["messages"],
                "metadata": metadata,
            }
            if tags_list:
                generation_payload["tags"] = tags_list
            trace.generation(**generation_payload)
        else:
            event_payload = {
                "name": f"{task_name}:{str(uuid.uuid4())}",
                "metadata": metadata,
                "input": body["messages"],
            }
            if tags_list:
                event_payload["tags"] = tags_list
            trace.event(**event_payload)

        return body

    async def outlet(self, body: dict, user: Optional[dict] = None) -> dict:
        if not self.langfuse:
            self.set_langfuse()
            if not self.langfuse:
                return body

        chat_id = body.get("chat_id")

        if chat_id == "local":
            session_id = body.get("session_id")
            chat_id = f"temporary-session-{session_id}"

        if chat_id not in self.chat_traces:
            return body

        trace = self.chat_traces[chat_id]

        messages = body.get("messages", [])
        assistant_message = get_last_assistant_message(messages)
        assistant_message_obj = get_last_assistant_message_obj(messages)

        usage = None
        if assistant_message_obj:
            info = assistant_message_obj.get("usage", {})
            if isinstance(info, dict):
                input_tokens = info.get("prompt_eval_count") or info.get("prompt_tokens")
                output_tokens = info.get("eval_count") or info.get("completion_tokens")
                if input_tokens is not None and output_tokens is not None:
                    usage = {
                        "input": input_tokens,
                        "output": output_tokens,
                        "unit": "TOKENS",
                    }

        metadata = body.get("metadata", {})
        task_name = metadata.get("task", "llm_response")
        tags_list = self._build_tags(task_name)

        trace.update(output=assistant_message)

        metadata["type"] = task_name
        metadata["interface"] = "open-webui"

        if task_name in self.GENERATION_TASKS:
            model_id = self.model_names.get(chat_id, {}).get("id", body.get("model"))
            model_name = self.model_names.get(chat_id, {}).get("name", "unknown")
            model_value = (
                model_name
                if self.valves.use_model_name_instead_of_id_for_generation
                else model_id
            )
            metadata["model_id"] = model_id
            metadata["model_name"] = model_name

            generation_payload = {
                "name": f"{task_name}:{str(uuid.uuid4())}",
                "model": model_value,
                "input": messages,
                "metadata": metadata,
                "usage": usage,
            }
            if tags_list:
                generation_payload["tags"] = tags_list
            trace.generation().end(**generation_payload)
            self.log(f"Generation ended for chat_id: {chat_id}")
        else:
            event_payload = {
                "name": f"{task_name}:{str(uuid.uuid4())}",
                "metadata": metadata,
                "input": messages,
            }
            if usage:
                event_payload["metadata"]["usage"] = usage
            if tags_list:
                event_payload["tags"] = tags_list
            trace.event(**event_payload)
            self.log(f"Event logged for chat_id: {chat_id}")

        self.langfuse.flush()
        return body
