from src.domain.fs.abstract import AbstractFS


class MemoryFS(AbstractFS):
    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}
        self.healthy: bool = True

    async def put(self, key: str, content: str | bytes) -> None:
        self.files[key] = content.encode() if isinstance(content, str) else content

    async def get(self, key: str) -> bytes | None:
        return self.files.get(key)

    async def exists(self, key: str) -> bool:
        return key in self.files

    async def delete(self, key: str) -> None:
        self.files.pop(key, None)

    async def presigned_url(self, key: str, *, expire: int) -> str:
        return f"memory://{key}?expire={expire}"

    async def ping(self) -> bool:
        return self.healthy

    async def dispose(self) -> None:
        ...
