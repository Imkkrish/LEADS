from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict


class Connection(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: Optional[str] = None
    connections_accepted_datetime: Optional[str] = None
    profile_url: Optional[str] = None


class ConnectionsPage(BaseModel):
    model_config = ConfigDict(extra="ignore")

    page_type: Literal["connections"] = "connections"
    connections: list[Connection] = []


class Message(BaseModel):
    model_config = ConfigDict(extra="ignore")

    sender: Optional[str] = None
    message: Optional[str] = None
    datetime: Optional[str] = None


class Conversation(BaseModel):
    model_config = ConfigDict(extra="ignore")

    conversation: Optional[str] = None
    profile_url: Optional[str] = None
    messages: list[Message] = []


class MessagesPage(BaseModel):
    model_config = ConfigDict(extra="ignore")

    page_type: Literal["messages"] = "messages"
    conversations: list[Conversation] = []
