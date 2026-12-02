"""A small, local Markdown store for explicitly reviewed knowledge."""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from continuvault.security import reject_possible_secret

_HEADER_START = "<!-- continuvault:metadata\n"
_HEADER_END = "\n-->\n"
_SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


@dataclass(frozen=True, slots=True)
class KnowledgeArticle:
    slug: str
    title: str
    status: str
    content: str
    source: str
    created_at: str
    reviewed_at: str | None
    reviewer: str | None
    evidence: str | None
    tags: list[str]
    path: Path


class ReviewedKnowledgeStore:
    """Store Markdown drafts separately; expose only explicitly reviewed notes."""

    def __init__(self, directory: str | os.PathLike[str]) -> None:
        self.root = Path(directory).expanduser().resolve()
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        if not self.root.is_dir():
            raise NotADirectoryError(self.root)
        if os.name != "nt":
            os.chmod(self.root, 0o700)

    @staticmethod
    def _validate_slug(slug: str) -> str:
        if not isinstance(slug, str) or not _SLUG.fullmatch(slug):
            raise ValueError("Knowledge slug must use lowercase letters, numbers, and hyphens.")
        return slug

    def _path_for(self, slug: str) -> Path:
        safe_slug = self._validate_slug(slug)
        path = self.root / f"{safe_slug}.md"
        if path.is_symlink():
            raise ValueError("Knowledge article symlinks are not allowed.")
        return path

    @staticmethod
    def _render(metadata: dict[str, Any], content: str) -> str:
        payload = json.dumps(metadata, ensure_ascii=False, sort_keys=True)
        return f"{_HEADER_START}{payload}{_HEADER_END}# {metadata['title']}\n\n{content.strip()}\n"

    def _load(self, path: Path) -> KnowledgeArticle:
        if path.is_symlink() or not path.is_file():
            raise KeyError(f"Knowledge article not found: {path.stem}")
        try:
            text = path.read_text(encoding="utf-8")
            if not text.startswith(_HEADER_START):
                raise ValueError("Missing ContinuVault knowledge metadata.")
            end = text.find(_HEADER_END, len(_HEADER_START))
            if end < 0:
                raise ValueError("Malformed ContinuVault knowledge metadata.")
            metadata = json.loads(text[len(_HEADER_START) : end])
            if (
                not isinstance(metadata, dict)
                or metadata.get("format") != "continuvault.knowledge.v1"
            ):
                raise ValueError("Unsupported ContinuVault knowledge format.")
            body = text[end + len(_HEADER_END) :]
            heading = f"# {metadata['title']}\n\n"
            if not body.startswith(heading):
                raise ValueError("Knowledge title does not match its Markdown heading.")
            content = body[len(heading) :].rstrip()
            if (
                metadata.get("status") == "reviewed"
                and metadata.get("content_sha256")
                != hashlib.sha256(content.encode("utf-8")).hexdigest()
            ):
                raise ValueError("Knowledge content has changed since review.")
            return KnowledgeArticle(
                slug=metadata["slug"],
                title=metadata["title"],
                status=metadata["status"],
                content=content,
                source=metadata["source"],
                created_at=metadata["created_at"],
                reviewed_at=metadata.get("reviewed_at"),
                reviewer=metadata.get("reviewer"),
                evidence=metadata.get("evidence"),
                tags=metadata.get("tags", []),
                path=path,
            )
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError) as exc:
            raise ValueError(f"Cannot read ContinuVault knowledge article: {path.name}") from exc

    def _write_atomic(self, path: Path, text: str) -> None:
        descriptor, temporary_name = tempfile.mkstemp(prefix=".continuvault-", dir=self.root)
        temporary = Path(temporary_name)
        try:
            if os.name != "nt":
                os.fchmod(descriptor, 0o600)
            with os.fdopen(descriptor, "w", encoding="utf-8") as output:
                output.write(text)
                output.flush()
                os.fsync(output.fileno())
            os.replace(temporary, path)
        except BaseException:
            temporary.unlink(missing_ok=True)
            raise

    def create(self, slug: str, title: str, content: str, *, source: str) -> KnowledgeArticle:
        path = self._path_for(slug)
        if path.exists():
            raise FileExistsError(path)
        if not isinstance(title, str) or not title.strip() or "\n" in title:
            raise ValueError("Knowledge title must be one non-empty line.")
        if not isinstance(content, str) or not content.strip():
            raise ValueError("Knowledge content must be non-empty text.")
        if not isinstance(source, str) or not source.strip():
            raise ValueError("Knowledge source must be non-empty text.")
        for field, value in (("title", title), ("content", content), ("source", source)):
            reject_possible_secret(value, field=f"knowledge {field}")
        metadata = {
            "format": "continuvault.knowledge.v1",
            "slug": slug,
            "title": title.strip(),
            "status": "draft",
            "source": source.strip(),
            "content_sha256": hashlib.sha256(content.strip().encode("utf-8")).hexdigest(),
            "created_at": _now(),
            "reviewed_at": None,
            "reviewer": None,
            "evidence": None,
            "tags": [],
        }
        descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as output:
                output.write(self._render(metadata, content))
                output.flush()
                os.fsync(output.fileno())
        except BaseException:
            path.unlink(missing_ok=True)
            raise
        return self._load(path)

    def approve(
        self,
        slug: str,
        *,
        reviewer: str,
        evidence: str,
        tags: list[str] | None = None,
    ) -> KnowledgeArticle:
        path = self._path_for(slug)
        article = self._load(path)
        if article.status != "draft":
            raise ValueError("Only a draft knowledge article can be reviewed.")
        if not isinstance(reviewer, str) or not reviewer.strip():
            raise ValueError("reviewer must be non-empty text.")
        if not isinstance(evidence, str) or not evidence.strip():
            raise ValueError("Review evidence must be non-empty.")
        clean_tags = [] if tags is None else tags
        if not isinstance(clean_tags, list) or any(
            not isinstance(tag, str) or not tag.strip() for tag in clean_tags
        ):
            raise ValueError("tags must be a list of non-empty strings.")
        for field, value in (
            ("reviewer", reviewer),
            ("review evidence", evidence),
            *[("knowledge tag", tag) for tag in clean_tags],
        ):
            reject_possible_secret(value, field=field)
        metadata = {
            "format": "continuvault.knowledge.v1",
            "slug": article.slug,
            "title": article.title,
            "status": "reviewed",
            "source": article.source,
            "content_sha256": hashlib.sha256(article.content.encode("utf-8")).hexdigest(),
            "created_at": article.created_at,
            "reviewed_at": _now(),
            "reviewer": reviewer.strip(),
            "evidence": evidence.strip(),
            "tags": sorted(set(tag.strip() for tag in clean_tags)),
        }
        self._write_atomic(path, self._render(metadata, article.content))
        return self._load(path)

    def get_reviewed(self, slug: str) -> KnowledgeArticle:
        article = self._load(self._path_for(slug))
        if article.status != "reviewed":
            raise KeyError(f"Knowledge article is not reviewed: {slug}")
        return article

    def list_reviewed(self) -> list[KnowledgeArticle]:
        articles = [
            self._load(path) for path in sorted(self.root.glob("*.md")) if not path.is_symlink()
        ]
        return [article for article in articles if article.status == "reviewed"]

    def reset_all(self, *, confirm: bool = False) -> int:
        """Delete Markdown knowledge files only after explicit confirmation."""
        if confirm is not True:
            raise ValueError("Explicit confirmation is required to reset reviewed knowledge.")
        deleted = 0
        for path in self.root.glob("*.md"):
            if path.is_symlink() or not path.is_file():
                continue
            path.unlink()
            deleted += 1
        return deleted
