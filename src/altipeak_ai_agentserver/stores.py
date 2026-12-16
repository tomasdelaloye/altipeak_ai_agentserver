import json
from agent_framework import AgentSession, SessionStore
from agent_framework_foundry_hosting import StoreProvider
from azure.ai.agentserver.core import AgentConfig, FoundryAgentRequestContext
from redis.asyncio import Redis


class RedisSessionStore(SessionStore):
    def __init__(
        self,
        redis_client: Redis,
        *,
        key_prefix: str = "agent_session:",
        ttl_seconds: int | None = 60 * 60 * 24 * 7
    ) -> None:
        super().__init__()
        self._redis = redis_client
        self._key_prefix = key_prefix
        self._ttl_seconds = ttl_seconds

    def _key(self, session_id: str) -> str:
        return f"{self._key_prefix}{session_id}"

    async def get(self, session_id: str) -> AgentSession | None:
        SessionStore.validate_session_id(session_id)
        raw = await self._redis.get(self._key(session_id))
        if raw is None:
            return None
        return AgentSession.from_dict(json.loads(raw))

    async def set(self, session_id: str, session: AgentSession) -> None:
        SessionStore.validate_session_id(session_id)
        payload = json.dumps(session.to_dict())
        await self._redis.set(self._key(session_id), payload, ex=self._ttl_seconds)

    async def delete(self, session_id: str) -> None:
        SessionStore.validate_session_id(session_id)
        await self._redis.delete(self._key(session_id))


class RedisSessionStoreProvider(StoreProvider[SessionStore]):
    def __init__(
        self,
        *,
        redis_url: str,
        ttl_seconds: int | None = 60 * 60 * 24 * 7
    ) -> None:
        self._store = RedisSessionStore(Redis.from_url(redis_url), ttl_seconds=ttl_seconds)

    def get_store(self, *, config: AgentConfig, platform_context: FoundryAgentRequestContext) -> SessionStore:
        return self._store
